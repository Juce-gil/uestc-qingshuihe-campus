"""Render the saved cameras with Unreal's viewport. Start with -ExecCmds="py <path>" in a disposable editor instance."""
from pathlib import Path
import unreal as u
import math,json,os,time,traceback

base=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
photo_data=json.loads((base/'SourceAssets'/'manifest.json').read_text(encoding='utf8'))['photoViews']
TAG=os.environ.get('QING_MAP','Campus')
frames=Path(os.environ.get('QING_FRAMES',base/'Saved'/'CampusFrames'))
frames.mkdir(parents=True,exist_ok=True)
names=os.environ.get('QING_SHOTS','avenue clock main atrium waterlight').split()
w=int(os.environ.get('QING_WIDTH',1280));h=int(w*9/16)
L=u.get_editor_subsystem(u.LevelEditorSubsystem)
S=u.get_editor_subsystem(u.UnrealEditorSubsystem)
A=u.get_editor_subsystem(u.EditorActorSubsystem)
T=time.monotonic
log={'level':TAG,'size':[w,h],'images':[],'failures':[]}
def note(m):
    log['status']=m
    (frames/'summary.json').write_text(json.dumps(log,indent=2,ensure_ascii=False),encoding='utf8')
    u.log('[QingFilm] '+m)
def command(s):
    u.SystemLibrary.execute_console_command(S.get_editor_world(),s)
class Shoot:
    phase='boot'
    at=T()
    i=0
    recording=None
    warm=0
    def reset_if_moved(self):
        # A piloted editor viewport can receive movement events while a shot warms up.
        here,rotation,fov=self.fixed_view[self.key]
        loc=self.cam.get_actor_location()
        angle=self.cam.get_actor_rotation()
        lens=self.cam.get_component_by_class(u.CameraComponent)
        delta=(loc-here).length()
        spin=max(abs((getattr(angle,a)-getattr(rotation,a)+180)%360-180) for a in ['pitch','yaw','roll'])
        if delta<.05 and spin<.001 and abs(lens.get_editor_property('field_of_view')-fov)<.001:return False
        self.cam.set_actor_location_and_rotation(here,rotation,False,True)
        lens.set_editor_property('field_of_view',fov)
        S.set_level_viewport_camera_info(here,rotation)
        L.pilot_level_actor(self.cam)
        log.setdefault('recenters',[]).append([self.key,round(delta,3),round(spin,4)])
        if len(log['recenters'])>120:raise RuntimeError('The editor camera is receiving repeated external input.')
        return True
    def close(self):
        self.phase='end'
        u.unregister_slate_post_tick_callback(self.handle)
        u.SystemLibrary.quit_editor()
    def next(self,s):
        self.phase=s;self.at=T();self.warm=0
    def run(self,dt):
        self.warm+=1
        age=T()-self.at
        if self.phase=='boot':
            if self.warm<2:return
            target='/Game/Qing/Maps/'+TAG
            if S.get_editor_world().get_name()!=TAG:
                if not L.load_level(target):raise RuntimeError('Could not load: '+target)
            self.cams={}
            for a in A.get_all_level_actors():
                if not isinstance(a,u.CameraActor):continue
                name=a.get_actor_label()
                key=name.split(' · ')[-1]
                if key in photo_data or key in names:self.cams[key]=a
                for code,p in zip(('LIB','PIN','LIR','DOR','DIN'),('图书馆','品学楼','立人楼','学知苑','银杏苑')):
                    if name.startswith(p) and name.endswith('入口'):self.cams[code]=a
            self.fixed_view={k:(a.get_actor_location(),a.get_actor_rotation(),a.get_component_by_class(u.CameraComponent).get_editor_property('field_of_view')) for k,a in self.cams.items()}
            note('Cameras '+str(sorted(self.cams)))
            L.editor_set_game_view(True)
            for cmd in ['r.ScreenPercentage 100','r.MotionBlurQuality 0','r.DepthOfFieldQuality 0',
                        'r.Tonemapper.Sharpen 0.4','r.Shadow.MaxResolution 2048','r.Shadow.CSM.MaxCascades 5',
                        'r.Streaming.FullyLoadUsedTextures 1','r.SceneColorFringeQuality 0','t.MaxFPS 32',
                        'DisableAllScreenMessages']:
                command(cmd)
            self.next('choose')
        elif self.phase=='choose':
            if self.i==len(names):
                note('Complete');self.close();return
            self.key=names[self.i];self.cam=self.cams.get(self.key)
            if not self.cam:
                log['failures'].append('Missing camera '+self.key)
                self.i+=1;return
            self.path=frames/(self.key+'.png')
            if self.path.exists():raise RuntimeError('Please choose an empty render directory')
            note('Warmup '+self.key)
            if L.get_pilot_level_actor():L.eject_pilot_level_actor()
            S.set_level_viewport_camera_info(self.cam.get_actor_location(),self.cam.get_actor_rotation())
            L.pilot_level_actor(self.cam)
            L.editor_set_game_view(True)
            self.next('warm')
        elif self.phase=='warm':
            if self.reset_if_moved():
                self.next('warm')
                return
            if self.warm<(88 if self.i==0 else 14) or age<(5.8 if self.i==0 else .92):return
            here,angle,fov=self.fixed_view[self.key]
            log.setdefault('views',{})[self.key]=[round(x,4) for x in (here.x,here.y,here.z,angle.pitch,angle.yaw,angle.roll,fov)]
            note('Rendering '+self.key)
            self.recording=u.AutomationLibrary.take_high_res_screenshot(w,h,str(self.path).replace('\\','/'),self.cam,False,False)
            self.next('shot')
        elif self.phase=='shot':
            if self.path.exists() and self.path.stat().st_size>256 and age>.65:
                log['images'].append([self.key,self.path.stat().st_size])
                note('Saved '+self.key+' '+str(self.path.stat().st_size))
                self.i+=1;self.next('choose')
            elif age>75:
                raise RuntimeError('Did not receive capture: '+self.key)
    busy=False
    def tick(self,dt):
        # Compiling a shader can pump Slate again before this call returns.
        if self.busy:return
        self.busy=True
        try:self.run(dt)
        except Exception:
            log['failures'].append(traceback.format_exc())
            note('Failed '+str(log['failures'][-1]))
            self.close()
        finally:self.busy=False
job=Shoot()
job.handle=u.register_slate_post_tick_callback(job.tick)
note('Ready')

