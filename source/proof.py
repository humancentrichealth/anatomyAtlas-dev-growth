# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Replay the signed sections and measure landmarks on native MESH payloads."""
from pathlib import Path
from math import dist, acos, degrees
from bisect import bisect_right
from collections import Counter
import importlib.util
import runpy
import struct
import sys
import author as a
from screen import screen

W=a.P/"anatomy-wave77/ax-thoracic-t1-t12-complete-r4"
sys.path.insert(1,str(W))
old=sys.modules.pop("author")
render_spec=importlib.util.spec_from_file_location("prior_cut_renderer",W/"cut_replay.py")
render=importlib.util.module_from_spec(render_spec)
try:
    spec=importlib.util.spec_from_file_location("author",W/"author.py")
    context=importlib.util.module_from_spec(spec)
    sys.modules["author"]=context
    spec.loader.exec_module(context)
    render_spec.loader.exec_module(render)
finally:
    sys.modules["author"]=old
    sys.path.remove(str(W))
B=runpy.run_path(str(a.P/"anatomy-wave68/found-ledger-ids-r2/author.py"))
C=a.ROOT/"canonical"

def role(kind):
    path=a.stage_path(kind)/"export"
    stem=a.SLUG if kind=="primary" else kind
    return path/(stem+".10d"),path/(stem+".sdfb")

def section_payload(leaf, kind):
    source=leaf.read_bytes()
    pos,n=struct.unpack_from("<II",source,56)
    i=next(i for i in range(pos,pos+24*n,24) if source[i]==kind)
    offset,length=struct.unpack_from("<II",source,i+4)
    return source[offset:offset+length]

def ranges(path,labels):
    data=section_payload(path,13)
    assert data[:4]==b"MAT4"
    records,spans,_,stride=struct.unpack_from("<IIII",data,8)
    assert spans==records==len(labels),(records,spans,len(labels))
    offset=len(data)-spans*stride
    return {name:tuple(x//3 for x in struct.unpack_from("<II",data,offset+i*stride)) for i,name in enumerate(labels)}

def parts(path,layout="coronal"):
    _,labels,_,_=a.model(layout)
    mesh=a.A["mesh_surface"](path)
    indices=ranges(path,[key for key,_ in labels])
    return {k:mesh[start:start+n] for k,(start,n) in indices.items()}

def cut(mesh,plane,depth=0):
    obj=a.A["cut_contours"](mesh,plane)
    loops=[x for x in obj["loops"] if x["nestingDepth"]==depth]
    assert len(loops)==1 and not obj["openVertices"], (len(loops),obj["openVertices"])
    p=loops[0]
    chain=p["sectionCoordinates"]
    perimeter=sum(dist(u,v) for u,v in zip(chain,chain[1:]+chain[:1]))*1000
    return {**p,"perimeterMm":perimeter,"planeABCD":plane}

def native_cap(kind, primary, primary_parts):
    source,field=role(kind)
    descriptor=next((source.parent/"sections").glob("*.json"))
    receipt=a.read(descriptor)
    plane=a.focus_plane(kind)
    assert receipt["source_sha256"]==a.pin(source)["sha256"]
    assert section_payload(source,24)==field.read_bytes()
    sd,cs,w,steps,size,sp,_=render.renderer_graph(field)
    vol=(size[0],w((0,0,0)),w(tuple(x-1 for x in size)),render.Values(size[0],sd))
    raw=render.aperture_report(vol,plane)
    assert raw["lumenTriangles"]==receipt["lumen_triangles"] and raw["tissueTriangles"]==receipt["cut_wall_triangles"]
    local=cut(a.A["mesh_surface"](source),plane,1)
    condition=render.centroid_condition(local["sectionCoordinates"],[0,2])
    groups=[]
    for profile in raw["apertures"]:
        good=[t for t in profile["nativeTriangles"] if condition(render.world(t))]
        groups.append(dict(rawTriangles=len(profile["nativeTriangles"]),genuineLumenTriangles=len(good),
                          areaMm2=sum(t[3] for t in good)*1e6))
    true=sum(r["genuineLumenTriangles"] for r in groups)
    assert true>=350 and len(groups)==1 and receipt["cut_wall_triangles"]>=200,(kind,true,groups)
    wall,lumen,number=a.LOCAL[kind]
    whole=cut(primary_parts[a.FOCUS+"_"+wall]+primary_parts[a.FOCUS+"_"+lumen],plane,1)
    area=abs(whole["areaMm2"]-local["areaMm2"])
    tr=a.PANEL[a.FOCUS]*.001
    pt=list(local["centroidM"]);pt[0]+=tr
    center=1000*dist(pt,whole["centroidM"])
    assert area/local["areaMm2"]<.04 and center<.02,(kind,area,center)
    center_local=local["centroidM"]
    lattice=B["field_lattice"](field)
    def sample(xyz):
        value=B["sample_tetra"](lattice,[1000*x for x in xyz])
        return None if value is None else 1000*value
    _,t,h,hc,tc,ac,*_=a.STAGES[a.FOCUS]
    shifts={"cranial":.031*hc,"thoracic":.029*tc,"visceral":.037*ac}
    wall_trials=[]
    for axis in (0,2):
        for steps in range(-40,41):
            point=list(center_local)
            point[axis]+=1000**-1*shifts[kind]*steps*.045
            sign=sample(point)
            if sign is not None:wall_trials.append((sign,point))
    wall_sign,wall_point=min(wall_trials)
    assert sample(center_local)>0 and wall_sign<0,(kind,sample(center_local),wall_sign)
    return dict(iri=a.iri(a.TARGETS[number]),member=descriptor.name,source=a.pin(source),field=a.pin(field),
                descriptor=a.pin(descriptor),planeABCD=plane,wall=receipt["cut_wall_triangles"],
                rawLumen=receipt["lumen_triangles"],trueTriangles=true,groups=groups,
                nativeLocalContour=local,nativePrimaryContour=whole,registeredPrimary=a.pin(primary),
                localToPrimaryTranslationM=[tr,0,0],registrationCenterDeltaMm=center,registrationAreaDeltaMm2=area,
                fluidCenterSignedDistanceMm=sample(center_local),occupiedWallSignedDistanceMm=wall_sign,
                occupiedWallWitnessM=wall_point)

def closest(mesh,point):
    guess=tuple(v*.001 for v in point)
    candidate=min((p for face in mesh for p in face),key=lambda p:dist(p,guess))
    return [x*1000 for x in candidate]

def center_ring(mesh, ring):
    got={tuple(closest(mesh,p)) for p in ring}
    assert len(got)==len(ring),(len(got),len(ring))
    return [sum(p[i] for p in got)/len(got) for i in range(3)]

def measurements(primary,pieces):
    out=[]
    profiles={name:parts(role(name)[0],name) for name in ("head","thorax","abdomen")}
    for stage, (age,t,h,hc,tc,ac,*_) in a.STAGES.items():
        shift=a.PANEL[stage]
        key=lambda role:stage+"_"+role
        shell=pieces[key("somatic_outline")]
        outline=a.body(stage)
        rump=center_ring(shell,[a.transform(stage,"coronal",p) for p in outline[0]])
        crown=center_ring(shell,[a.transform(stage,"coronal",p) for p in outline[-1]])
        chin_ring=outline[14]
        chin=closest(shell,a.transform(stage,"coronal",max(chin_ring,key=lambda p:p[2])))
        limb=a.limbs(stage)
        legs=limb["left_leg"][0]
        heel=closest(pieces[key("left_leg")],a.transform(stage,"coronal",min(legs[-2],key=lambda p:p[2])))
        H,CRL,CHL=[dist(crown,p) for p in (chin,rump,heel)]
        circum={}
        for name,y in (("head",t+.5*h),("thorax",.725*t),("abdomen",.4*t)):
            # Shift all selected stations onto one exact common axial comparison plane.
            local=cut(profiles[name][key("somatic_outline")],[0,1,0,0])
            native=cut(shell,[0,1,0,-y*.001])
            assert abs(native["perimeterMm"]-local["perimeterMm"])<.12,(stage,name,native["perimeterMm"],local["perimeterMm"])
            circum[name]=dict(primary=native,comparison=local,companionSource=a.pin(role(name)[0]),
                              primaryToCompanionTranslationM=[0,-y*.001,0])
        segment={}
        for side in ("left","right"):
            for part in ("femur","tibia","humerus","radius_ulna"):
                name=side+"_"+part
                authored=limb[name.replace("radius_ulna","radius-ulna")][0]
                vertices=pieces[key(name)]
                first,last=(center_ring(vertices,[a.transform(stage,"coronal",p) for p in r]) for r in (authored[0],authored[-1]))
                segment[name]=dict(proximalMm=first,distalMm=last,lengthMm=dist(first,last))
        rim=a.pelvic(stage)
        pelvic_pts={}
        for name in ("right_iliopubic_rim","left_iliopubic_rim","sacral_promontory"):
            authored=rim[name][0]
            part=pieces[key(name)]
            pelvic_pts[name]=[center_ring(part,[a.transform(stage,"coronal",p) for p in r]) for r in authored]
        rr,ll,sp=(pelvic_pts[name] for name in ("right_iliopubic_rim","left_iliopubic_rim","sacral_promontory"))
        pub=[(x+y)*.5 for x,y in zip(rr[-1],ll[-1])]
        posterior=sp[len(sp)//2]
        width=dist(rr[2],ll[2])
        c=dist(rr[-2],ll[-2])
        u,v=dist(rr[-2],pub),dist(ll[-2],pub)
        angle=degrees(acos(max(-1,min(1,(u*u+v*v-c*c)/(2*u*v)))))
        hc,tc,ac=(circum[x]["primary"]["perimeterMm"] for x in ("head","thorax","abdomen"))
        out.append(dict(stage=stage,orientation="X left, Y superior, Z anterior",panelCenterXMm=shift,
            ageConvention=("Carnegie morphology stage 23; approximately 56–57 postovulatory days; chart knot proxy not GA diagnosis"
                           if stage=="cs23" else "Exact completed obstetric gestational weeks"),
            curveKnotObstetricWeekApproximation=age,crownMm=crown,mentonMm=chin,rumpMm=rump,leftHeelMm=heel,
            crownMentonMm=H,crownRumpMm=CRL,crownHeelMm=CHL,headOverCRL=H/CRL,headOverCHL=H/CHL,
            headCircumferenceMm=hc,thoracicCircumferenceMm=tc,abdominalCircumferenceMm=ac,
            thoraxOverAbdomen=tc/ac,headOverAbdomen=hc/ac,sections=circum,limbSegments=segment,
            pelvis=dict(modelIliopubicWidthMm=width,modelSacropubicDistanceMm=dist(pub,posterior),
                   nativeModelPubicArchAngleDegrees=angle,promontoryCenterMm=posterior,pubicCenterMm=pub,
                   tissue=("cartilaginous primordia" if stage=="cs23" else "resolved ostéochondral landmarks"))))
    assert out[1]["headOverCRL"]>.45 and .21<out[-1]["headOverCHL"]<.28
    assert all(row["thoraxOverAbdomen"]<1 for row in out)
    assert out[-2]["headOverAbdomen"]>1>out[-1]["headOverAbdomen"]
    return out

def crossing_source(path,folder):
    if not (folder/"fast-triangle-crossings.json").exists():
        screen(folder,path)
    result=a.read(folder/"fast-triangle-crossings.json")
    names=[key for key,_ in a.model("coronal")[1]]
    starts=[x[0] for x in ranges(path,names).values()]
    contacts=Counter()
    other=Counter()
    examples={}
    for event in result["nonAdjacentCrossings"]:
        k,l=[names[bisect_right(starts,x)-1] for x in event["triangles"]]
        stage,k=k.split("_",1)
        _,l=l.split("_",1)
        p,q=event["triangleVertices"]
        if k=="somatic_outline" and l.endswith("_leg") and min(x[1] for x in p)>=-.000007 and max(x[1] for x in q)<=.000007:
            contacts[(stage,k,l)]+=1
            continue
        if k=="somatic_outline" and l.endswith("_arm"):
            sign=1 if l.startswith("left") else -1
            station=a.PANEL[stage]+sign*a.STAGES[stage][4]*.123
            if max(sign*(x[0]*1000-station) for x in p)<=.007 and min(sign*(x[0]*1000-station) for x in q)>=-.007:
                contacts[(stage,k,l)]+=1
                continue
        other[(stage,k,l)]+=1
        examples.setdefault((stage,k,l),event)
    return dict(raw=a.pin(folder/"fast-triangle-crossings.json"),pairs=result["testedPairs"],
                classifiedContacts=[[list(k),v] for k,v in contacts.items()],
                unresolved=[[list(k),v,examples[k]] for k,v in other.items()])

def run():
    C.mkdir(exist_ok=True)
    primary,field=role("primary")
    ident=B["identity_from_10d"](primary)
    assert ident["mesh_triangle_count"]>=6000 and all(ident["has_"+k] for k in ("holo","sdfb","skl2","cbld"))
    assert section_payload(primary,24)==field.read_bytes()
    pieces=parts(primary)
    rows=measurements(primary,pieces)
    physical={kind:native_cap(kind,primary,pieces) for kind in a.LOCAL}
    a.write(C/"cut-proof.json",a.licensed(primary=a.pin(primary),field=a.pin(field),native=ident,targets=physical))
    a.write(C/"physical-allometry.json",a.licensed(primary=a.pin(primary),stages=rows,
        lengthConvention="Straight metric 3D landmark chords at the modeled poses. This preparation uses separately labeled crown-to-rump and crown-to-heel denominators. Bone cap-centre distance is an effective synthetic shaft length.",
        circumferenceConvention="Exact axial intersection perimeter of the somatic shell, excluding extremities and inner contours. Synthetic anatomical loci resemble clinical landmarks; a model outline is not an ultrasound acquisition.",
        thoraxRatioScope="Primary source finds TC/AC about 0.89 in normal 16–40 GA specimens. Earlier stage measurements are teaching geometry; actual late crossover is HC/AC.",
        pelvicScope="Whole-model teaching inlet proxies. Published MRI cohort is 72 humans between 50 and 225 mm CRL. The adjusted group contrasts cannot classify individual fetal specimens; extending shape to GA30 or term is illustrative."))
    geo=crossing_source(primary,a.ROOT/"geometry-selected")
    a.write(C/"geometry-review.json",a.licensed(primary=a.pin(primary),identity=ident,contacts=geo))
    assert not geo["unresolved"],[(x[0],x[1]) for x in geo["unresolved"]]

if __name__=="__main__":
    if len(sys.argv)>1:
        r=crossing_source(a.stage_path("witness")/"export/full-witness.10d",a.ROOT/("geometry-"+a.stage_path("witness").name.split("-")[1]))
        print("contact",sum(n for _,n in r["classifiedContacts"]))
        for k,n,_ in r["unresolved"]:
            print(k,n)
    else:
        run()
