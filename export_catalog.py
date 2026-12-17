"""Export the catalogue with separate bulk permissions for editorial pages."""
import argparse
import json
from pathlib import Path
from build import catalog

def export(path):
    data=catalog(bulk=True)
    data.pop('land',None)
    path.write_text(json.dumps({'schema_version':1,'catalogue':data},ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    export(p.parse_args().output)
