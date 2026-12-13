from .project import part

def attach(p, name, parent=None, pivot=None):
    child = part(p, name)
    if parent:
        node = parent
        while node:
            if node == name:
                raise ValueError("Boucle entre les parties")
            node = part(p, node)["parent"]
    child["parent"] = parent
    if pivot:
        child["pivot"] = pivot
