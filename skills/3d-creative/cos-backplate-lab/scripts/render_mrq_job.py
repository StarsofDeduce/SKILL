"""Run one saved UE5 Movie Render Queue job in a disposable editor.
Auto uses current RHI evidence and live CVars. Switch passes only on a queue copy.
Never edit project settings, saved jobs, maps, cameras or a user's active queue.
"""
from pathlib import Path
import json
import re
import sys


def check(v,msg):
    if not v:
        raise ValueError(msg)


def option(command, name):
    found=re.search(r'(?:^|\s)-'+re.escape(name)+r'=(?:"([^"]+)"|([^\s"]+))',command,re.I)
    return (found.group(1) or found.group(2)) if found else ''


def path_capability(meta, cvars):
    """Unknown, disabled or contradictory evidence is never a positive result."""
    selected=re.findall(r'LogRHI:\s+RHI\s+(\S+)\s+with Feature Level\s+(\S+)\s+is supported and will be used',meta,re.I)
    api,sm=selected[-1] if selected else ('unknown','unknown')
    models=re.findall(r'LogRHI:\s+Name:\s*([^\r\n]+)',meta)
    rt=re.findall(r'LogRendererCore:\s+Ray tracing is (enabled|disabled)\b',meta,re.I)
    shaders=re.findall(r'LogRendererCore:\s+Ray tracing shaders are (enabled|disabled)\b',meta,re.I)
    issues=[]
    if api.upper() not in ('D3D12','VULKAN') or sm.upper()!='SM6':
        issues.append('unconfirmed_sm6_rhi')
    if not rt or rt[-1].lower()!='enabled':
        issues.append('runtime_rt_not_enabled')
    if not shaders or shaders[-1].lower()!='enabled':
        issues.append('ray_tracing_shaders_unavailable')
    for name in ('r.RayTracing','r.PathTracing','r.SkinCache.CompileShaders'):
        if cvars.get(name)!=1:
            issues.append(name)
    if cvars.get('r.RayTracing.EnableOnDemand')==1 and cvars.get('r.RayTracing.Enable')!=1:
        issues.append('runtime_rt_switched_off')
    return dict(ready=not issues,rhi=api,feature_level=sm,adapter=models[-1].strip() if models else None,
                cvars=cvars,blocked=issues)


def choose(cfg, available, capability):
    """available maps saved job names to their actual enabled pass."""
    mode=cfg.get('render','Auto')
    name=cfg['job']
    check(mode in ('Auto','PathTracer','Deferred'),'Unsupported render mode')
    check(name in available,'Primary job missing or ambiguous')
    main=available[name]
    if mode=='PathTracer':
        check(capability['ready'],'Path Tracer unavailable: '+', '.join(capability['blocked']))
        check(main==mode,'Save the requested Path Tracer job')
        return name,main
    if mode=='Deferred':
        check(main==mode,'Save the requested Deferred job')
        return name,main
    check(main in ('PathTracer','Deferred'),'Require one classic Path Tracer or Deferred pass')
    desired='PathTracer' if capability['ready'] else 'Deferred'
    if main==desired:
        return name,main
    other=cfg.get('deferred_job') if desired=='Deferred' else None
    if other:
        check(available.get(other)=='Deferred','Check the optional saved Deferred job')
        return other,'Deferred'
    # A named fallback is optional. Only adapt a standard, single-pass copy.
    return name,desired


def enabled_mode(config):
    passes=[s for s in config.get_all_settings() if isinstance(s,ue.MoviePipelineDeferredPassBase)
            and s.is_enabled()]
    if len(passes)!=1:
        return 'unsupported'
    cls=passes[0].get_class()
    if cls==ue.MoviePipelineDeferredPass_PathTracer.static_class():
        return 'PathTracer'
    if cls==ue.MoviePipelineDeferredPassBase.static_class():
        return 'Deferred'
    return 'unsupported'


def switch_copy(config, previous, desired):
    # Keep the source asset immutable, including saved post-process and stencil settings.
    classes={'PathTracer':ue.MoviePipelineDeferredPass_PathTracer,'Deferred':ue.MoviePipelineDeferredPassBase}
    check(enabled_mode(config)==previous,'Check active render passes in duplicated preset')
    if previous==desired:
        return
    old=config.find_setting_by_class(classes[previous],False,True)
    check(old and previous in classes and desired in classes,'Unsupported automatic pass change')
    values={}
    for attr in ('accumulator_includes_alpha','disable_multisample_effects','additional_post_process_materials',
                 'render_main_pass','add_default_layer','actor_layers','data_layers'):
        value=old.get_editor_property(attr)
        values[attr]=list(value) if attr in ('additional_post_process_materials','actor_layers','data_layers') else value
    check(values['render_main_pass'],'Enable the main image pass in the saved job')
    config.remove_setting(old)
    new=config.find_or_add_setting_by_class(classes[desired],False,True)
    check(new,'Cannot create the requested render pass in the queue copy')
    for attr,value in values.items():
        new.set_editor_property(attr,value)
    check(enabled_mode(config)==desired,'Automatic render pass change failed')
    log('SWITCH',previous,desired,'temporary copy')


def detect(command):
    filename=option(command,'abslog')
    data=''
    if filename and Path(filename).is_absolute() and Path(filename).suffix.lower()=='.log':
        try:
            raw=Path(filename).read_text(encoding='utf-8-sig',errors='replace')
            cmd=next((s for s in raw.splitlines() if s.startswith('LogInit: Command Line:')),'').lower()
            if filename.lower() in cmd and option(command,'PairJob').lower() in cmd:
                data=raw
        except OSError:
            pass
    values={}
    for k in ('r.RayTracing','r.PathTracing','r.SkinCache.CompileShaders',
              'r.RayTracing.EnableOnDemand','r.RayTracing.Enable'):
        try:
            values[k]=int(ue.SystemLibrary.get_console_variable_int_value(k))
        except (AttributeError,RuntimeError,TypeError,ValueError):
            values[k]=None
    return path_capability(data,values)


def log(*words):
    ue.log('PAIR '+' '.join(map(str,words)))


def error(executor,pipeline,fatal,error_message):
    errors.append(bool(fatal))
    ue.log_error('PAIR JOB ERROR '+str(fatal)+' '+str(error_message))


def done(executor,success):
    try:
        # MRQ owns a private, fresh spool. The delivery only receives validated PNGs.
        staging=folder/'.mrq'
        images=[p for p in staging.glob('*.exr') if p.stat().st_size>128]
        valid=bool(success) and not any(errors) and bool(images)
        prints={}
        if valid:
            sys.path.insert(0,str(Path(__file__).resolve().parent))
            import print_density
            try:
                for image in sorted(staging.glob('*.png')):
                    check(not image.is_symlink(), 'Unexpected MRQ PNG link')
                    prints[image.name]=print_density.export(image,folder/image.name)
                for master in images:
                    check(not master.is_symlink() and not (folder/master.name).exists(), 'Unexpected EXR path')
                    master.rename(folder/master.name)
                for name in prints:
                    (staging/name).unlink()
                if not any(staging.iterdir()):
                    staging.rmdir()
            except (OSError,ValueError) as exc:
                valid=False
                proof['print_error']=str(exc)
                ue.log_error('PAIR PRINT ERROR '+str(exc))
        proof.update(queue_success=bool(success),exr_files=sorted(p.name for p in images),png_print=prints,passed=valid)
        with (folder/'ue_device.json').open('x',encoding='utf-8')as f:
            json.dump(proof,f,ensure_ascii=False,indent=2)
        log('QUEUE END',valid)
    finally:
        ue.EditorPythonScripting.set_keep_python_script_alive(False)


def model_receipt(spec,cfg):
    # The independently saved UE project is still subject to its own runtime and camera checks.
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import detail_gate as gate
    check(cfg.get('detail') and cfg.get('blender_scene'),'Set detail and blender_scene for the verified modelling pass')
    shot=(spec.parent/cfg['blender_scene']).resolve()
    check(shot.is_file() and shot.suffix.lower()=='.blend','Missing approved Blender project')
    folder=gate.resolve(spec.parent/cfg['detail'])
    receipt=gate.admit(folder,shot,cfg.get('blender_frame'))
    w,h=receipt['camera']['size']
    x,y=cfg['size']
    check(abs(w*y-h*x)<=max(w,h,x,y),'UE film gate and reviewed aspect do not match')
    return dict(scene_sha256=receipt['scene_sha256'],review_sha256=receipt['review_sha256'],
                frame=receipt['camera']['frame'],minimum_passed=receipt['minimum_passed'])


def run():
    global system,jobs,job,worker,completed,failed,folder,proof,errors
    errors=[]
    command=ue.SystemLibrary.get_command_line()
    low=command.lower()
    check('-unattended' in low and '-executepythonscript=' in low,'Use an unattended editor')
    check('-nullrhi' not in low,'A real render requires an active RHI')
    spec=Path(option(command,'PairJob'))
    check(spec.is_absolute() and spec.suffix.lower()=='.json','Give -PairJob=absolute_file_path.json')
    cfg=json.loads(spec.read_text(encoding='utf-8-sig'))
    cfg.setdefault('render','Auto')
    approval=model_receipt(spec,cfg)
    log('DETAIL',json.dumps(approval,ensure_ascii=False))
    take=cfg['take']
    check(re.fullmatch('[A-Za-z0-9][A-Za-z0-9_]{0,46}',take),'Choose an unused take name')
    for key in ('queue','level','sequence'):
        path=cfg[key]
        check(path.startswith('/Game/') and '..' not in path and '.' not in path and '\\' not in path
              and ue.EditorAssetLibrary.does_asset_exist(path),'Check package name '+key)
    src=ue.EditorAssetLibrary.load_asset(cfg['queue'])
    check(isinstance(src,ue.MoviePipelineQueue),'Specify an MRQ queue asset')
    capabilities=detect(command)
    log('CAPABILITY',json.dumps(capabilities,ensure_ascii=False))
    get=lambda obj,key:obj.get_editor_property(key)
    saved={}
    modes={}
    for candidate in src.get_jobs():
        key=str(get(candidate,'job_name'))
        if key not in (cfg['job'],cfg.get('deferred_job')):
            continue
        check(key not in saved,'Duplicate MRQ job name')
        saved[key]=candidate
        modes[key]=enabled_mode(candidate.get_configuration())
    chosen,mode=choose(cfg,modes,capabilities)
    system=ue.get_editor_subsystem(ue.MoviePipelineQueueSubsystem)
    jobs=system.get_queue()
    check(not system.is_rendering() and len(jobs.get_jobs())==0,'Editor queue is busy')
    job=jobs.duplicate_job(saved[chosen])
    check(job and len(jobs.get_jobs())==1,'Queue copy failed')
    def pathkey(k):
        return cfg[k]+'.'+cfg[k].split('/')[-1]
    for k,j in [('level','map'),('sequence','sequence')]:
        actual=get(job,j).export_text().strip('"')
        check(actual==pathkey(k),'Job reference mismatch '+k+' '+actual)
    job.set_is_enabled(True)
    config=job.get_configuration()
    check(config!=saved[chosen].get_configuration(),'Refuse to change the stored preset')
    switch_copy(config,modes[chosen],mode)
    check(enabled_mode(saved[chosen].get_configuration())==modes[chosen],'Source changed')
    proof=dict(schema='cos-ue-device-1',requested=cfg['render'],selected=mode,
               job=chosen,take=take,capability=capabilities,original=modes[chosen],
               switched=modes[chosen]!=mode,detail=approval)
    log('DEVICE',json.dumps(proof,ensure_ascii=False))
    find=config.find_setting_by_class
    check(find(ue.MoviePipelineImageSequenceOutput_EXR),'Save EXR output in the MRQ preset')
    out=find(ue.MoviePipelineOutputSetting)
    r=get(out,'output_resolution')
    check([r.x,r.y]==cfg['size'],'Wrong output resolution')
    settings=find(ue.MoviePipelineAntiAliasingSetting)
    check(settings is not None,'Require explicit sampling settings')
    sample=get(settings,'spatial_sample_count')
    temp=get(settings,'temporal_sample_count')
    check(sample>=1 and temp>=1 and sample*temp>=cfg.get('min_samples',1),'Check saved sample count')
    folder=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()))/'MovieRenders'/'COSStills'/take
    folder.mkdir(exist_ok=False,parents=True)
    staging=folder/'.mrq'
    staging.mkdir()
    out.set_editor_property('output_directory',ue.DirectoryPath(staging.as_posix()))
    out.set_editor_property('file_name_format',take+'_{sequence_name}_{frame_number}')
    out.set_editor_property('override_existing_output',False)
    log('START',take,mode,str(r.x)+'x'+str(r.y),pathkey('level'),pathkey('sequence'))
    log('PASS','MoviePipelineDeferredPass_PathTracer' if mode=='PathTracer' else 'MoviePipelineDeferredPassBase')
    log('SAMPLES',sample,temp)
    log('OUTPUT',folder)
    worker=ue.MoviePipelinePIEExecutor()
    completed=worker.on_executor_finished_delegate
    failed=worker.on_executor_errored_delegate
    completed.add_callable_unique(done)
    failed.add_callable_unique(error)
    ue.EditorPythonScripting.set_keep_python_script_alive(True)
    try:
        system.render_queue_with_executor_instance(worker)
    except Exception:
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        raise


if __name__=='__main__':
    import unreal as ue
    run()
