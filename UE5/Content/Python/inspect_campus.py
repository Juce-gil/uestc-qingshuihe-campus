"""Reopen a saved UE map in a fresh process and inspect the actual actors and imported render data."""
from pathlib import Path
import json, math, os, traceback, collections
import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
TAG=os.environ.get('QING_MAP','Campus')
DEST=ROOT/'Saved'/('Check_'+TAG+'.json')
MANIFEST=json.loads((ROOT/'SourceAssets'/'manifest.json').read_text(encoding='utf8'))
rows=MANIFEST['objects']
report={'version':u.SystemLibrary.get_engine_version(),'level':TAG,'failures':[],'notes':[]}
def flush():
    DEST.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    u.log('[QingCheck] '+str(report.get('summary',report.get('failures'))))
def xyz(v):
    return [round(getattr(v,k),5) for k in 'xyz']
def inspect():
    L=u.get_editor_subsystem(u.LevelEditorSubsystem)
    S=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    A=u.get_editor_subsystem(u.EditorActorSubsystem)
    target='/Game/Qing/Maps/'+TAG
    if not L.load_level(target):raise RuntimeError('Failed to reopen '+target)
    actors=A.get_all_level_actors()
    inventory=collections.Counter(a.get_class().get_name() for a in actors)
    report['actors']=dict(inventory)
    report['camera_actors']=[a.get_actor_label() for a in actors if isinstance(a,u.CameraActor)]
    report['starts']=[xyz(a.get_actor_location()) for a in actors if isinstance(a,u.PlayerStart)]
    rev=ROOT/'SourceAssets'/'Campus14.json'
    live=json.loads(rev.read_text(encoding='utf8')) if TAG!='Campus' and rev.exists() else dict(sets=[],retired=[])
    update=ROOT/'SourceAssets'/'Campus15.json'
    edition=json.loads(update.read_text(encoding='utf8')) if TAG!='Campus' and update.exists() else dict(sets=[],retired=[],views=[])
    live['sets']+=edition['sets']
    report['locations15']=[v['key']for v in edition['views']]
    excluded=set(live['retired']+edition['retired'])
    report['removed_meshes']=sorted(excluded)
    rows=[r for r in MANIFEST['objects'] if r['id'] not in excluded]
    desc={r['file'].split('.')[0]+'_'+r['id']:r for r in rows}
    short={r['id']:r for r in rows}
    color,uv,tri,verts,caps,nmat,inst,leaves=0,0,0,0,0,0,0,0
    materials=collections.Counter();found=set();no_colors=[];no_uv=[];mismatch=[];delta=[]
    uvfn=getattr(S,'get_num_uv_channels',None) or getattr(S,'get_num_u_v_channels',None)
    report['uv_function']=str(uvfn is not None)
    extras=json.loads((ROOT/'SourceAssets'/'Accents.json').read_text(encoding='utf8')) if TAG!='Campus' else {'objects':[],'cameras':[]}
    details={'Accents_'+item['id']:item for item in extras['objects'] if item['id'] not in excluded}
    if TAG!='Campus':
        scenic=json.loads((ROOT/'SourceAssets'/'Scenic.json').read_text(encoding='utf8'))
        details.update({'Scenic_'+item['id']:item for item in scenic['objects']})
        lob_path=ROOT/'SourceAssets'/'Lobbies.json'
        if lob_path.exists():
            lobbies=json.loads(lob_path.read_text(encoding='utf8'))
            details.update({'Lobbies_'+item['id']:item for item in lobbies['objects']})
        rd=ROOT/'SourceAssets'/'ReadingDetails.json'
        if rd.exists():
            reading=json.loads(rd.read_text(encoding='utf-8-sig'))
            details.update({'ReadingDetails_'+item['id']:item for item in reading['objects']})
        for label in ('CampusLife', 'Shores', 'PlazaPolish', 'AutumnGrove', 'Stonework', 'Eastbank', 'RoomCraft', 'CampusGarden', 'Riverside', 'WindowStudy', 'Courtyard', 'Stacks', *live['sets']):
            detail_path=(ROOT/'SourceAssets'/(label+'.json'))
            if detail_path.exists():
                cfg=json.loads(detail_path.read_text(encoding='utf-8-sig'))
                details.update({label+'_'+item['id']:item for item in cfg['objects']})
                if label in ('PlazaPolish','AutumnGrove','RoomCraft','Riverside','CampusGarden','WindowStudy','Courtyard','Stacks',*live['sets']):
                    checks=cfg.get('lights',[])
                    allnames={j['name'] for j in checks}
                    wanted={j['name'] for j in checks if TAG=='Night' or (not j.get('night_only',True) and TAG in j.get('tones',['Day','Dusk']))}
                    actual=[a.get_actor_label() for a in actors if isinstance(a,u.PointLight) and a.get_actor_label() in allnames]
                    if set(actual)!=wanted or len(actual)!=len(wanted):report['failures'].append('Ornament lights '+label)
                    report.setdefault('detail_lights',{})[label]=len(actual)
                if label=='Shores':
                    wanted={s['name'] for s in cfg['lights']} if TAG=='Night' else set()
                    actual=[a.get_actor_label() for a in actors if isinstance(a,u.PointLight) and a.get_actor_label().startswith('主楼 · 草坪灯')]
                    if set(actual)!=wanted or len(wanted)!=len(actual):report['failures'].append('Check promenade lights')
                    report['promenade_lights']=len(actual)
    accents={}; sky_mesh=False; mismatch_accent=[];added_delta=[]
    near_plants=collections.Counter(); near_bad=[]
    if TAG!='Campus':
        plantfile=json.loads((ROOT/'SourceAssets'/'Woodland.json').read_text(encoding='utf8'))
        species={'Woodland_'+r['id']:r for r in plantfile['objects']}
    for a in actors:
        for h in a.get_components_by_class(u.InstancedStaticMeshComponent):
            m=h.get_editor_property('static_mesh')
            if m and 'QingSpray' in m.get_name():
                k=h.get_instance_count()
                inst+=k;leaves+=k*m.get_num_triangles(0)
            if m and TAG!='Campus' and m.get_name().startswith('Woodland_'):
                kind=m.get_name()
                q=species[kind]
                near_plants[kind]+=h.get_instance_count()
                surf=h.get_material(0)
                expected='M_Q_'+q['role']+('_Night' if TAG=='Night' else '')
                if not surf or surf.get_name()!=expected:near_bad.append([kind,'material',surf.get_name() if surf else None])
                if m.get_num_triangles(0)!=q['tri'] or not S.has_vertex_colors(m):near_bad.append([kind,'geometry'])
                if h.get_editor_property('instance_end_cull_distance')!=(26000 if q['role']=='Canopy' else 4200):near_bad.append([kind,'end_distance',h.get_editor_property('instance_end_cull_distance')])
        if not isinstance(a,u.StaticMeshActor):continue
        c=a.get_component_by_class(u.StaticMeshComponent)
        m=c.get_editor_property('static_mesh')
        if not m:
            report['failures'].append('Missing mesh on '+a.get_actor_label());continue
        name=m.get_name()
        if any(name==old or name.endswith('_'+old) for old in excluded):
            report['failures'].append('Unwanted and superseded mesh '+name)
        if name in details:
            row=details[name]
            n=m.get_num_triangles(0)
            if n!=row['tri']:added_delta.append([name,n-row['tri']])
            surf=c.get_material(0)
            expected='M_Q_'+row['role']+('_Night' if TAG=='Night' else '')
            if not surf or surf.get_name()!=expected:mismatch_accent.append(name)
            if (str(c.get_collision_profile_name())=='BlockAll')!=row['collision']:mismatch.append(name)
            if n<.985*row['tri'] or not S.has_vertex_colors(m) or (uvfn and uvfn(m,0)<1):
                report['failures'].append('Detail geometry '+name)
            accents[name]=n
        if name=='Sphere' and c.get_material(0):
            sky_mesh=c.get_material(0).get_name()=='M_Q_Sky_'+TAG and str(c.get_collision_profile_name())=='NoCollision'
        r=desc.get(name) or short.get(name)
        if not r:continue
        found.add(r['id'])
        n=m.get_num_triangles(0)
        tri+=n;verts+=S.get_number_verts(m,0)
        if n!=r['tri']:delta.append([name,n-r['tri']])
        if n==0:report['failures'].append(name+' has no triangles')
        if S.has_vertex_colors(m):color+=1
        else:no_colors.append(name)
        if uvfn:
            if uvfn(m,0)>0:uv+=1
            else:no_uv.append(name)
        surface=c.get_material(0)
        if TAG!='Campus' and r['id']=='SM_Wildfowl':
            if not surface or surface.get_name()!='M_Q_Drift'+('_Night' if TAG=='Night' else ''):report['failures'].append('Waterbird material')
        if TAG!='Campus' and r['id']=='SM_Motto':
            if not surface or surface.get_name()!='M_Q_Court'+('_Night' if TAG=='Night' else ''):report['failures'].append('Inscription material')
        if surface:
            materials[surface.get_name()]+=1;nmat+=1
        else:
            report['failures'].append('Missing surface on '+name)
        blocks=str(c.get_collision_profile_name())=='BlockAll'
        caps+=int(blocks)
        if blocks!=r['collision']:mismatch.append(name)
    if not report['starts']:report['failures'].append('No player start')
    missing=sorted(set(short)-found)
    if missing:report['failures'].append({'missing_meshes':missing})
    if len(report['camera_actors'])<len(MANIFEST['photoViews'])+len(MANIFEST['players']):
        report['failures'].append('Missing camera actors')
    if mismatch:report['failures'].append({'collision_mismatch':mismatch})
    if TAG!='Campus':
        report['woodland']={'types':len(near_plants),'instances':sum(near_plants.values()),'visible_to_m':{'branches':260,'grass':42.0},'trees':sum(x for k,x in near_plants.items() if 'GroveFringe' in k),'tufts':sum(x for k,x in near_plants.items() if 'VergeGrass' in k)}
        if any(near_plants[k]!=len(v['transforms']) for k,v in species.items()):report['failures'].append('Woodland instance count mismatch')
        if near_bad:report['failures'].append({'plants':near_bad})
        spray=json.loads((ROOT/'SourceAssets'/'Sprays.json').read_text(encoding='utf8'))
        if inst!=spray['instances']:report['failures'].append('Unexpected foliage instance count '+str(inst))
        if not sky_mesh:report['failures'].append('Missing sky dome or invalid sky collision')
        if len(accents)!=len(details):report['failures'].append('Supplementary mesh count')
        if mismatch_accent:report['failures'].append({'accent_materials':mismatch_accent})
        detail_views=ROOT/'SourceAssets'/'DetailViews.json'
        expected_views=json.loads(detail_views.read_text('utf8')) if detail_views.is_file() else []
        report['locations14']=[v['key'] for v in live.get('views',[])]
        visitors=ROOT/'Content'/'CampusData'/'visitors.tsv'
        if live['sets']:
            people=[row.split('\t') for row in visitors.read_text('utf8').splitlines() if row]
            report['people_by_density']=[sum(int(p[0])<=i for p in people)for i in range(4)]
            if {int(p[1])for p in people}!=set(range(8)):report['failures'].append('Missing visitor style')
            rig=None
            for i in range(1,9):
                sk=u.EditorAssetLibrary.load_asset('/Game/Qing/Walkers/SK_Walker%02d'%i)
                assert sk and len(sk.get_editor_property('materials'))==1
                assert sk.get_editor_property('materials')[0].get_editor_property('material_interface').get_name()=='M_Walker'
                if not rig:rig=sk.get_editor_property('skeleton')
                assert rig==sk.get_editor_property('skeleton')
                guest=u.EditorAssetLibrary.load_asset('/Game/Qing/Walkers/SK_Seated%02d'%i)
                assert guest and guest.get_editor_property('skeleton')==rig
                assert guest.get_editor_property('materials')[0].get_editor_property('material_interface').get_name()=='M_Walker'
                food=u.EditorAssetLibrary.load_asset('/Game/Qing/Walkers/SK_Diner%02d'%i)
                assert food and food.get_editor_property('skeleton')==rig
                assert food.get_editor_property('materials')[0].get_editor_property('material_interface').get_name()=='M_Walker'
            assert report['people_by_density']==[0,70,208,300]
            assert sum(1 for v in people if int(v[2])==-2)==sum(1 for v in people if int(v[2])==-3)==12
            for clip,length in [('AS_Walk',32/30),('AS_Idle',4.),('AS_Read',4.8),('AS_Meal',5.2)]:
                seq=u.EditorAssetLibrary.load_asset('/Game/Qing/Walkers/'+clip)
                assert seq.get_editor_property('skeleton')==rig and abs(seq.get_play_length()-length)<.02
        for view in expected_views:
            label=view['title']+' · '+view['key']
            matches=[x for x in actors if isinstance(x,u.CameraActor) and x.get_actor_label()==label]
            if len(matches)!=1:
                report['failures'].append('Missing or duplicate camera '+label)
                continue
            pos=matches[0].get_actor_location()
            lens=matches[0].get_component_by_class(u.CameraComponent)
            dif=max(abs(a-b) for a,b in zip((.01*pos.x,-.01*pos.y,.01*pos.z),view['eye']))
            if dif>.002 or abs(lens.get_editor_property('field_of_view')-view['fov'])>.025:
                report['failures'].append('Check view '+label)
        if len(report['camera_actors'])!=len(expected_views)+len(MANIFEST['photoViews'])+len(MANIFEST['players'])+5+len(extras['cameras'])+len(scenic['cameras']):
            report['failures'].append('Unexpected camera count')
        if not any(isinstance(a,u.PostProcessVolume) for a in actors):report['failures'].append('No color grading')
        if TAG=='Night':
            lamps=[a for a in actors if isinstance(a,u.PointLight) and a.get_actor_label().startswith('林荫 ·')]
            if len(lamps)!=MANIFEST['stats']['wingLamps']:report['failures'].append('Missing path lights')
        if no_colors or no_uv:report['failures'].append('UV or colors missing')
        if any(not n.startswith('M_Q_') for n in materials):report['failures'].append('Missing look overrides')
        if TAG=='Night' and any(not n.endswith('_Night') for n in materials):report['failures'].append('Incorrect night surfaces')
    report['details']=accents;report['detail_deltas']=added_delta
    expected_base=sum(row['tri'] for row in rows)
    report['reference_triangles']=expected_base
    if tri < .997*expected_base:
        report['failures'].append('Unexpected triangle loss')
    if TAG!='Campus':
        # Validate animation links on the reloaded assets, not the creation code.
        players=[a for a in actors if isinstance(a,u.LevelSequenceActor) and a.get_actor_label()=='银杏 · 秋风循环']
        drifts=[a for a in actors if isinstance(a,u.StaticMeshActor) and a.get_actor_label().startswith('银杏 · 飘叶 ')]
        spots=[a for a in actors if isinstance(a,u.SpotLight) and a.get_actor_label().startswith('运动区 · 场灯 ')]
        report['floodlights']=len(spots)
        if len(spots)!=(24 if TAG=='Night' else 0):report['failures'].append('Floodlight count')
        if len(players)!=1:
            report['failures'].append('Leaf animation actor count')
        else:
            seq=players[0].get_sequence()
            play=players[0].get_editor_property('playback_settings')
            tracks=seq.get_bindings() if seq else []
            moving=sum(1 for d in drifts if d.get_component_by_class(u.StaticMeshComponent).get_editor_property('mobility')==u.ComponentMobility.MOVABLE)
            simple=sum(1 for b in tracks if len(b.get_tracks())==1 and len(b.get_tracks()[0].get_sections())==1)
            n=len(scenic['drift'])
            cfg={'asset':seq.get_name() if seq else None,'tracks':len(tracks),'frames':seq.get_playback_end() if seq else 0,
                 'fps':seq.get_display_rate().numerator if seq else 0,'moving':moving,'single_sections':simple,
                 'autoplay':play.get_editor_property('auto_play'),'loop':play.get_editor_property('loop_count').get_editor_property('value'),
                 'camera_cuts_disabled':play.get_editor_property('disable_camera_cuts')}
            report['leaf_animation']=cfg
            if not (cfg['asset']=='LS_Leaves_'+TAG and cfg['tracks']==moving==simple==len(drifts)==n and cfg['frames']==288 and cfg['fps']==24 and cfg['autoplay'] and cfg['loop']==-1 and cfg['camera_cuts_disabled']):
                report['failures'].append('Unexpected leaf animation settings')
        pulse=[a for a in actors if isinstance(a,u.LevelSequenceActor) and a.get_actor_label()=='西湖 · 天鹅嬉水']
        if len(pulse)!=1:
            report['failures'].append('Missing or duplicated swans actor')
        else:
            a=pulse[0]
            seq=a.get_sequence()
            playback=a.get_editor_property('playback_settings')
            settings={'asset':seq.get_name() if seq else None,'tracks':len(seq.get_bindings()) if seq else 0,
                      'autoplay':playback.get_editor_property('auto_play'),
                      'loop':playback.get_editor_property('loop_count').get_editor_property('value'),
                      'camera_cuts_disabled':playback.get_editor_property('disable_camera_cuts')}
            report['swans']=settings
            if not (settings['asset']=='LS_WestLake_'+TAG and settings['tracks']==11 and settings['autoplay'] and settings['loop']==-1 and settings['camera_cuts_disabled']):
                report['failures'].append('Waterfowl playback settings changed')
        pulse=[a for a in actors if isinstance(a,u.LevelSequenceActor) and a.get_actor_label()=='西湖 · 喷泉律动']
        if len(pulse)!=1:
            report['failures'].append('Missing or duplicated fountain actor')
        else:
            a=pulse[0]
            seq=a.get_sequence()
            playback=a.get_editor_property('playback_settings')
            settings={'asset':seq.get_name() if seq else None,'tracks':len(seq.get_bindings()) if seq else 0,
                      'autoplay':playback.get_editor_property('auto_play'),
                      'loop':playback.get_editor_property('loop_count').get_editor_property('value'),
                      'camera_cuts_disabled':playback.get_editor_property('disable_camera_cuts')}
            report['fountain']=settings
            if not (settings['asset']=='LS_Fountain_'+TAG and settings['tracks']==3 and settings['autoplay'] and settings['loop']==-1 and settings['camera_cuts_disabled']):
                report['failures'].append('Fountain playback settings changed')
        tour=u.EditorAssetLibrary.load_asset('/Game/Qing/Tours/LS_Campus_'+TAG)
        if not tour:report['failures'].append('Missing tour')
        else:
            tracks=tour.get_tracks()
            cuts=next(t for t in tracks if isinstance(t,u.MovieSceneCameraCutTrack))
            slices=sorted([[int(s.get_start_frame()),int(s.get_end_frame())] for s in cuts.get_sections()])
            report['tour']={'frames':tour.get_playback_end(),'cuts':len(slices),'fps':tour.get_display_rate().numerator,'camera_bindings':len(tour.get_bindings())}
            if (slices[0][0]!=0 or slices[-1][-1]!=tour.get_playback_end() or any(x[1]!=y[0] for x,y in zip(slices,slices[1:])) or len(slices)!=len(tour.get_bindings())):
                report['failures'].append('Tour timing')
        pilot=u.EditorAssetLibrary.load_asset('/Game/Qing/Tideborn/SK_Tideborn')
        mats=[slot.get_editor_property('material_interface') for slot in pilot.get_editor_property('materials')]
        ready=len(mats)==16 and all(m and m.get_name().startswith('M_Tide_') for m in mats)
        if not ready:report['failures'].append('Some pilot materials are not linked')
        mode=u.EditorAssetLibrary.load_blueprint_class('/Game/Qing/Flight/BP_GlideMode')
        pawntype=u.get_default_object(mode).get_editor_property('default_pawn_class')
        report['pilot']={'pawn':pawntype.get_name(),'linked_slots':sum(1 for m in mats if m)}
        if pawntype.get_name()!='BP_Tideborn_C':report['failures'].append('Flight mode has wrong player pawn')
        if not any(isinstance(a,u.StaticMeshActor) and a.get_component_by_class(u.StaticMeshComponent).get_editor_property('static_mesh').get_name().endswith('SM_JetCrown') and a.get_component_by_class(u.StaticMeshComponent).get_editor_property('mobility')==u.ComponentMobility.MOVABLE for a in actors):
            report['failures'].append('Crown is no longer movable')
    report.update({'materials':dict(materials),'no_color':no_colors,'no_uv':no_uv,'triangle_delta':delta,
        'summary':{'campus_meshes':len(found),'render_triangles':tri,'render_vertices':verts,
                  'meshes_with_vertex_colors':color,'with_material':nmat,'with_uv':uv,
                  'meshes_with_collision':caps,'cameras':len(report['camera_actors']),
                  'supplemental_meshes':len(accents),'supplemental_triangles':sum(accents.values()),'foliage_instances':inst,'instanced_leaf_triangles':leaves,'failures':len(report['failures'])}})
    flush()
if __name__=='__main__':
    try:
        for scenario in os.environ.get('QING_VALIDATE',TAG).split():
            TAG=scenario
            DEST=ROOT/'Saved'/('Check_'+TAG+'.json')
            report={'version':u.SystemLibrary.get_engine_version(),'level':TAG,'failures':[],'notes':[]}
            inspect()
            if report['failures']:raise ValueError(str(report['failures']))
            u.SystemLibrary.collect_garbage()
    except Exception:
        report['failures'].append(traceback.format_exc());flush();raise


