"""Map stable tree row IDs to inventory IDs, never row positions."""
class SelectionMap:
    def __init__(self):
        self._mapping = {}
    def clear(self):
        self._mapping.clear()
    def add(self, row_id, item_id):
        self._mapping[row_id] = item_id
    def resolve(self, rows):
        if len(rows) != 1 or rows[0] not in self._mapping:
            raise ValueError("Select one inventory item first")
        return self._mapping[rows[0]]
