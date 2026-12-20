"""Apply owner-approved, reversible listing changes without modifying resources."""
from pathlib import Path
import json, re, hashlib

class Visibility:
    def __init__(self, directory):
        self.items = {}
        self.hidden = set()
        for file in sorted(directory.glob('*.txt')):
            if not re.fullmatch(r'[0-9]{13}-[a-f0-9]{8}\.txt', file.name):
                continue
            change = file.read_text().strip()
            if not re.fullmatch(r'v1[.][0-9a-f]*[.][0-9a-f]*', change):
                raise ValueError(f'Invalid visibility change: {file.name}')
            _, hide, show = change.split('.')
            if len(hide)%10 or len(show)%10:
                raise ValueError(f'Incomplete change: {file.name}')
            self.hidden.update(re.findall('.{10}', hide))
            self.hidden.difference_update(re.findall('.{10}', show))

    def list_item(self, kind, key, name, group, url, tags=''):
        code = hashlib.sha256((kind+':'+key).encode()).hexdigest()[:10]
        if code in self.items:
            raise ValueError('Duplicate resource: '+key)
        visible = code not in self.hidden
        self.items[code] = dict(id=code, kind=kind, name=name, group=group, url=url, tags=tags, visible=visible)
        return visible

    def write(self, site):
        path = site/'toolkit'/'tools.js'
        if path.exists():
            data = json.loads(path.read_text().split('=',1)[1].strip().rstrip(';'))
            hidden = [url for name,url,desc,group in data
                      if not self.list_item('Toolkit',url,name,group,'https://'+url,desc)]
            (path.parent/'visibility.js').write_text('const hiddenTools = '+json.dumps(hidden)+';\n')
        (site/'portfolio-resources.json').write_text(json.dumps(list(self.items.values()),ensure_ascii=False,indent=1)+'\n')
