"""Public category hierarchy; original product category IDs remain stable."""
import json
from pathlib import Path

TREE = json.loads((Path(__file__).resolve().parents[1] / 'content/catalog/categories.json').read_text(encoding='utf-8'))
LEAVES = {child['id']: child for parent in TREE for child in parent.get('children', [parent])}
LABELS = {
    child['id']: parent['label'] + ' / ' + child['label'] if 'children' in parent else parent['label']
    for parent in TREE for child in parent.get('children', [parent])
}


def matches(product, category):
    if category == 'all':
        return True
    parent = next((item for item in TREE if item['id'] == category), None)
    members = [child['id'] for child in parent.get('children', [parent])] if parent else [category]
    return product['category'] in members


def category_url(category):
    for parent in TREE:
        for child in parent.get('children', []):
            if child['id'] == category:
                return 'products.html?category=' + parent['id'] + '&subcategory=' + child['slug']
    return 'products.html?category=' + category
