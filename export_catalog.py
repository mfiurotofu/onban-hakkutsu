"""Export the same validated public metadata used by the offline website."""
import argparse
import json
from pathlib import Path
from build import catalog

def export(path):
    data=catalog()
    data.pop('land',None)
    path.write_text(json.dumps({'schema_version':1,'catalogue':data},ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    export(p.parse_args().output)
