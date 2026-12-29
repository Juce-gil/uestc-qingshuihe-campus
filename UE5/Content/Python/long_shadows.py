"""Retain close-up CSM detail and cast silhouettes into lake and aerial views."""
import unreal as u
from pathlib import Path
import json, os, traceback
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
ed=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
report={'scenes':{},'errors':[]}
path=root/'Saved'/'LongShadows.json'
def save():path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
def update(tone):
    if not ed.load_level('/Game/Qing/Maps/'+tone):raise RuntimeError('Missing '+tone)
    marks=0
    for a in actors.get_all_level_actors():
        if isinstance(a,u.DirectionalLight):
            sun=a.get_component_by_class(u.DirectionalLightComponent)
            sun.modify()
            sun.set_editor_property('far_shadow_cascade_count',1 if tone!='Night' else 0)
            sun.set_editor_property('far_shadow_distance',137000.)
            sun.set_dynamic_shadow_cascades(4)
            sun.set_dynamic_shadow_distance_movable_light(28200.)
            sun.set_editor_property('cascade_distribution_exponent',2.84)
            sun.set_editor_property('shadow_bias',.61)
        elif isinstance(a,u.StaticMeshActor) and tone!='Night':
            c=a.get_component_by_class(u.StaticMeshComponent)
            mat=c.get_material(0)
            if mat and mat.get_name() in ('M_Q_Foliage','M_Q_Cladding','M_Q_Atrium','M_Q_District','M_Q_Stone') and c.get_editor_property('cast_shadow'):
                c.modify()
                c.set_editor_property('cast_far_shadow',True)
                marks+=1
    report['scenes'][tone]={'casters':marks,'main_m':sun.get_editor_property('dynamic_shadow_distance_movable_light')/100.,'far_m':sun.get_editor_property('far_shadow_distance')/100.,'cascades':sun.get_editor_property('far_shadow_cascade_count')}
    if not ed.save_current_level():raise RuntimeError('Could not save '+tone)
    save()
if __name__=='__main__':
    try:
        for s in os.environ.get('QING_TONES','Day Dusk Night').split():update(s)
    except Exception:
        report['errors'].append(traceback.format_exc());save();raise
