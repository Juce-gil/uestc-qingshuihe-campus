"""Distant haze, sky reflection, and sharp pavement on the three look maps."""
import unreal as u
from pathlib import Path
import os,json,traceback
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
output=root/'Saved'/'Atmosphere.json'
ed=u.get_editor_subsystem(u.LevelEditorSubsystem)
actor_sys=u.get_editor_subsystem(u.EditorActorSubsystem)
report={'tones':{},'errors':[]}
def save():
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
def adjust(tone):
    if not ed.load_level('/Game/Qing/Maps/'+tone):raise RuntimeError('Missing '+tone)
    actors=actor_sys.get_all_level_actors()
    fog=next(a for a in actors if isinstance(a,u.ExponentialHeightFog)).get_component_by_class(u.ExponentialHeightFogComponent)
    v,h,col={'Day':(.0088,.092,(.624,.744,.811)),'Dusk':(.0108,.106,(.77,.609,.482)),'Night':(.0065,.118,(.023,.034,.081))}[tone]
    fog.modify()
    for name,value in [('fog_density',v),('fog_height_falloff',h),('start_distance',5550.),('fog_cutoff_distance',350000.),('fog_inscattering_luminance',u.LinearColor(*col,1.))]:
        fog.set_editor_property(name,value)
    report['tones'][tone]={'density':fog.get_editor_property('fog_density'),'falloff':fog.get_editor_property('fog_height_falloff')}
    if not ed.save_current_level():raise RuntimeError('Failed '+tone)
    save()
if __name__=='__main__':
    try:
        for tone in os.environ.get('QING_TONES','Day Dusk Night').split():adjust(tone)
    except Exception:
        report['errors'].append(traceback.format_exc());save();raise
