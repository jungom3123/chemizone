"""Cross-process locking and recoverable publication of local build outputs."""
from contextlib import contextmanager
from pathlib import Path
import json
import logging
import os
import shutil
import threading
import uuid

class BuildBusyError(RuntimeError):
    pass

_mutex = threading.Lock()
_thread_locks = {}
_local = threading.local()

@contextmanager
def project_lock(root):
    root = Path(root).resolve()
    key = str(root)
    with _mutex:
        lock = _thread_locks.setdefault(key, threading.RLock())
    if not lock.acquire(blocking=False):
        raise BuildBusyError('다른 저장 또는 내보내기가 진행 중입니다. 완료 후 다시 시도해 주세요.')
    held = getattr(_local, 'held', {})
    _local.held = held
    handle = None
    try:
        if key not in held:
            folder = root/'production_artifacts'
            folder.mkdir(parents=True, exist_ok=True)
            handle = (folder/'build.lock').open('a+b')
            handle.seek(0, 2)
            if handle.tell() == 0:
                handle.write(b'0'); handle.flush()
            handle.seek(0)
            try:
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as error:
                raise BuildBusyError('다른 저장 또는 내보내기가 진행 중입니다. 완료 후 다시 시도해 주세요.') from error
        held[key] = held.get(key, 0) + 1
        try:
            yield
        finally:
            held[key] -= 1
            if held[key] == 0:
                del held[key]
    finally:
        if handle:
            handle.close()
        lock.release()

def _journal(root):
    return root/'production_artifacts/publication.json'

def _write_journal(path, data):
    temp = path.with_suffix('.tmp')
    with temp.open('w', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)

def _checked_entries(root, data):
    allowed = {root/'web_build', root/'production_artifacts/cafe24/chemizone-cafe24-site.zip',
               root/'production_artifacts/cafe24/upload-manifest.json'}
    staging = (root/'production_artifacts/builds').resolve()
    result = []
    for entry in data['entries']:
        item = {k: (root/entry[k]).resolve() for k in ['target', 'stage', 'backup']}
        if item['target'] not in allowed or not all(p.is_relative_to(staging) and p != staging for p in [item['stage'], item['backup']]):
            raise ValueError('Publication journal contains an unsafe path')
        if len(set(item.values())) != 3:
            raise ValueError('Publication paths must be distinct')
        result.append((item, bool(entry['existed'])))
    return result

def _remove(root, path):
    # Every recursive removal is confined to a checked staging path or the public output.
    path = path.resolve()
    staging = (root/'production_artifacts/builds').resolve()
    allowed = {root/'web_build', root/'production_artifacts/cafe24/chemizone-cafe24-site.zip',
               root/'production_artifacts/cafe24/upload-manifest.json'}
    if path not in allowed and not (path.is_relative_to(staging) and path != staging):
        raise ValueError('Refusing to remove a path outside publication outputs')
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)

def recover_publication(root):
    root = Path(root).resolve()
    journal = _journal(root)
    if not journal.exists():
        return
    data = json.loads(journal.read_text(encoding='utf-8'))
    entries = _checked_entries(root, data)
    if data['phase'] != 'committed':
        for item, existed in reversed(entries):
            target, stage, backup = item['target'], item['stage'], item['backup']
            if backup.exists():
                _remove(root, target)
                os.replace(backup, target)
            elif not existed and not stage.exists():
                _remove(root, target)
    for item, _ in entries:
        _remove(root, item['backup'])
        _remove(root, item['stage'])
    journal.unlink()

def publish(root, replacements):
    root = Path(root).resolve()
    recover_publication(root)
    transaction = root/'production_artifacts/builds'/('publish-'+uuid.uuid4().hex)
    transaction.mkdir(parents=True)
    entries = [{'target': str(target.resolve().relative_to(root)),
                'stage': str(stage.resolve().relative_to(root)),
                'backup': str((transaction/str(i)).relative_to(root)),
                'existed': target.exists()}
               for i, (stage, target) in enumerate(replacements)]
    data = {'phase': 'prepared', 'entries': entries}
    checked = _checked_entries(root, data)
    _write_journal(_journal(root), data)
    try:
        for item, existed in checked:
            item['target'].parent.mkdir(parents=True, exist_ok=True)
            if existed:
                os.replace(item['target'], item['backup'])
            os.replace(item['stage'], item['target'])
        data['phase'] = 'committed'
        _write_journal(_journal(root), data)
    except BaseException:
        recover_publication(root)
        raise
    # Publication is committed. Cleanup failure must not trigger a caller's content rollback.
    try:
        recover_publication(root)
        _remove(root, transaction)
    except OSError as error:
        logging.warning('Publication succeeded; cleanup will be retried on the next run: %s', error)
