"""Refresh material graphs of already placed assets. Intended for a project staging copy."""
from pathlib import Path
import unreal as u
import sys, json, os, traceback
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0,str(root/'Content'/'Python'))
import qing_style as surf
log={'rebuilt':[],'errors':[]}
out=root/'Saved'/'SurfaceCheck.json'
def put():out.write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    try:
        for tone in [False,True]:
            for role in os.environ.get('QING_SURFACES','Atrium Jet Leaf').split():
                m=surf.material(role,tone)
                log['rebuilt'].append(m.get_name())
                put()
        u.log('[QingSurface] Saved day and night surfaces')
    except Exception:
        log['errors'].append(traceback.format_exc());put();raise

