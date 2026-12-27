"""Offline viewer for the sixteen real exposure files and their review sheet."""
import html,json,os
from pathlib import Path
from urllib.parse import quote
import detail_gate as gate

def url(rel):
    return quote(str(rel).replace('\\','/'),safe='/._-')

def assembly_panel(record):
    if not record:
        return ""
    labels={"mount":"安装面","drive":"轴与孔","shell":"硬表面","row":"重复构件","cloth":"挂布"}
    rows=[]
    for r in record["checks"]:
        k=r["kind"]
        v=r.get("measured",{})
        if r.get("issues"):
            info="待复查"
        elif k in ("mount","drive"):
            info=f"横向偏差 {v['radial_mm']:.3f} mm　轴向 {v['axial_mm']:.3f} mm　夹角 {v['tilt_deg']:.3f}°"
        elif k=="shell":
            info=f"开边 {v['open_edges']}　异常边 {v['invalid_edges']}　退化面 {v['zero_faces']}"
            if "arc_radius_mm" in v:
                info+=f"　抽测半径 {v['arc_radius_mm']:.3f} mm"
        elif k=="row":
            info=f"实测 {v['observed_count']} / 计划 {v['expected_count']} 件　最大中心偏差 {v['max_center_error_mm']:.3f} mm"
        else:
            info=f"挂点偏移 {v['max_pin_shift_mm']:.3f} mm　垂落 {v['drop_mm']:.2f} mm　越界样本 {v['deep_samples']}"
            if "max_sink_mm" in v and "section_samples" in v:
                info+=f"　最大压入 {v['max_sink_mm']:.3f} mm　交截补测 {v['section_samples']} 点"
        rows.append('<div class="assyRow"><span>'+html.escape(labels[k])+'</span><b>'+
                    html.escape(r["id"])+'</b><span>'+'　'.join('<span style="white-space:nowrap">'+html.escape(q)+'</span>' for q in info.split('　'))+'</span></div>')
    return ('<details id="assembly" class="assy"><summary>装配实测　'+str(len(rows))+
            ' 项　·　第 '+str(int(record["frame"]))+' 帧</summary>'
            '<p class="minor">仅展示清单中指定的结构和采样点。分数仍由独立审片流程产生。</p>'+
            ''.join(rows)+'</details>')


def make(root,result,template=None,previous=None,summary=None,mini=None,external=None):
    root=Path(root).resolve()
    c=gate.load(root/'tiles.json')
    j=gate.load(root/'review.json')
    inv=gate.load(root/'subjects.json')
    by={x['id']:x for x in inv['objects']}
    joined=gate.merged_items(j,by)
    if template is None:template=Path(__file__).resolve().parent.parent/'assets'/'detail.html'
    if previous:
        previous=Path(previous).resolve()
        old=gate.load(previous/'tiles.json')
        gate.require(old.get('kind')=='grid4' and old['camera']['size']==c['camera']['size'] and
            old['camera']['frame']==c['camera']['frame'] and old['camera']['world_matrix']==c['camera']['world_matrix']and
            old['camera']['lens']==c['camera']['lens'] and old['camera']['focus']==c['camera']['focus']
            and all(old['camera'].get(k)==c['camera'].get(k) for k in ('shift','sensor','pixel_aspect','projection','aperture','dof','blur')) and
            old['padding']==c['padding'],'Use the same saved camera for comparisons')
    import blind
    signed=result.get('blind',{}).get('verified') is True
    def notes(record,prefix):
        if not signed:
            record=dict(record, **dict.fromkeys(gate.FIELDS))
            record['note']='等待独立审片，制作者提供的数值不参与计分'
        k=record['id']
        problems=[]
        for name,why in zip(gate.FIELDS,('位置与接触','建模精度','材质与光影','使用痕迹')):
            v=record.get(name)
            if type(v) not in (int,float):problems.append(why+'待评')
            elif not result['threshold']<=v<=10:problems.append(why+'未达标')
        if not record.get('note'):problems.append('缺观察依据')
        problems.extend(map(str,record.get('issues')or []))
        if not problems and (prefix,k) in unresolved:problems.append('还需补充关联证据或处理工程问题')
        stamp=record.get('wear_detail') or {}
        amount={'light':'轻微','moderate':'适中','heavy':'明显'}.get(stamp.get('intensity'),'待定')
        detail='痕迹 · '+amount+'　'+str(stamp.get('location')or '位置待查')+'。'+str(stamp.get('cause')or '原因待查')+'。保留 '+str(stamp.get('protected')or '保护区域待查')+'。'
        return dict(id=k,s=[record.get(v)for v in gate.FIELDS],note=record.get('note',''),wear=detail,
           bad=problems,ok=not problems)
    unresolved=set()
    for e in result['errors']:
        token=e.rsplit(' · ',1)[0].split(' ',1)
        if len(token)==2:unresolved.add(tuple(token))
    cam=c['camera'];title=Path(c['source_name']).stem+' · 逐区审片'
    m=dict(title=title,meta='%s　·　%d × %d　·　第 %d 帧　·　%s / %s'%(cam['camera'],*cam['size'],cam['frame'],c['name'],c['backend']),
       shot='%s 采样上限 · %s'%(c['samples'],'硬件光追已开启' if all(r.get('hardware_rt')is True for r in c['rows'])else '未使用已核实的硬件光追'),
       note='行按 A 至 D 从上往下，列按 1 至 4 从左往右。每格单独追踪光线，保留相邻画面。位置、建模、材质和使用痕迹取最低分。',
       blind=blind.photos_for_page(result.get('blind')),
       author=j.get('reviewer','') if signed else '',limits=(j.get('limits')or '')+' '+(j.get('inventory_note')or ''),before=bool(previous),passed=result['passed'],
       threshold=result['threshold'],okzones=result['passed_count']['zones'],okitems=result['passed_count']['items'],
       links=[['逐区记录','tiles.json'],['物件清单','subjects.json'],['独立审片原表','review.json'],['核验清单','check.json']],
       proof={},zones=[],items=[])
    lookup={r['id']:r for r in j['zones']}
    for i,shot in enumerate(c['rows']):
        cr=lookup[shot['id']]
        p=notes(cr,'zones')
        p.update(name=cr.get('title',''),core=shot['core'],rect=shot['rect'],size=shot['size'],pic=url(shot['file']))
        if mini:p['small']=mini(root,shot)
        if previous:
            x=old['rows'][i]
            gate.require(x['id']==p['id'] and x['rect']==p['rect'] and gate.hashfile(gate.safe(previous,x['file']))==x['sha256'],'Invalid earlier image')
            p['old']=url(os.path.relpath(previous/x['file'],root))
            if mini:p['oldSmall']=mini(previous,x)
        m['zones'].append(p)
    for rec in joined:
        meta=by[rec['id']]
        p=notes(rec,'items')
        p.update(name=meta.get('name')or meta['id'],g=rec.get('group') or meta.get('group')or '其他物件',
          src=meta.get('source')or meta.get('type')or '场景物件',z=rec['zones'],refs=rec['proof'])
        m['items'].append(p)
    for key,row in j.get('proof',{}).items():
        m['proof'][key]=dict(url=url(row['file']),label=row.get('title')or key,
            pic=Path(row['file']).suffix.lower()in('.png','.jpg','.jpeg','.webp'))
    if external:external(m)
    if summary:m['history']=summary
    payload=json.dumps(m,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    text=template.read_text('utf-8')
    gate.require(text.count('@@DATA@@')==1 and text.count('@@TITLE@@')==1,'Unexpected HTML template')
    page=text.replace('@@TITLE@@',html.escape(m['title'])).replace('@@DATA@@',payload)
    if inv.get('assembly'):
        page=page.replace('</header>', '</header>'+assembly_panel(inv['assembly']),1)
    return page.encode('utf-8')
