# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Assemble, validate and freeze the five-stage prenatal teaching package."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from math import hypot
import json,os,subprocess,sys
import author as a
import proof as p
import semantics as s

C=a.C
PRIMARY,FIELD=p.role("primary")
def preview():
    C.mkdir(exist_ok=True)
    d=C/"preview"
    if not d.exists():a.N(C,["preview","--asset",PRIMARY,"--out",d],C/"native-preview.log",timeout=480,gpu=True)
    r=a.read(d/"review-receipt.json")
    assert r["source"]["sha256"]==a.pin(PRIMARY)["sha256"] and len(r["views"])==3
    for v in r["views"]:a.pin(d/v["file"],v["sha256"])

def validate_model():
    fields=[dict(name=k,value=v,claim_basis=b) for k,v,b in (
          ("height_or_length_m",0.469685589,"Derived"),("body_mass_kg",None,"Unknown"),("cortical_bmd_g_cm3",None,"Unknown"),
          ("kinematic_solver_regime","Measured stage landmarks and independently evaluated Allometry SKL2 channels","ModelAssumption"),
          ("joint_swing_twist_limits",[0,0,0,0],"ModelAssumption"),
          ("musculotendon_actuation_pathways",None,"Unknown"),("multiscale_strata_l0_l6",["L0","L1","L2","L3","L4","L5","L6QuantumPhysics"],"Derived"))]
    args=dict(subject_class="HumanAnatomy",asset_10d_path=str(C/"export"/a.LEAF),fields=fields,
              data_ttl=(C/"element.n3").read_text(encoding="utf-8"),shapes_ttl=(C/"element.shacl.ttl").read_text(encoding="utf-8"))
    calls=[dict(jsonrpc="2.0",id=1,method="initialize",params=dict(protocolVersion="2025-03-26",capabilities={},clientInfo=dict(name=a.PRODUCER,version="1"))),
           dict(jsonrpc="2.0",method="notifications/initialized"),
           dict(jsonrpc="2.0",id=2,method="tools/call",params=dict(name="synth_validate_model",arguments=args))]
    r=subprocess.run([str(a.A["SYNTH"]),"mcp"],cwd=C,env=dict(os.environ,SYNTH_INPUT_ROOT="C:/github",SYNTH_OUTPUT_ROOT=a.ROOT.as_posix()),
                     input="\n".join(map(json.dumps,calls))+"\n",capture_output=True,encoding="utf-8",timeout=150,check=True)
    native=next(k for k in map(json.loads,r.stdout.splitlines()) if k.get("id")==2)
    result=native["result"]["structuredContent"]
    assert result["status"]=="pass" and result["shacl_extension_validation"]["conforms"],result
    a.write(C/"native-model-validation.json",a.licensed(modelFields=fields,response=native))

def verify():
    def strict():
        root=C/"strict";root.mkdir(exist_ok=True)
        a.N(C,["produce","--reopen",C/a.BUNDLE,"--out",root/a.BUNDLE,"--export-dir",root/"export"],C/"native-strict.log",timeout=450)
        assert a.pin(C/a.BUNDLE)["sha256"]==a.pin(root/a.BUNDLE)["sha256"]
    def outputs():
        path=C/"native-output-verification.log"
        a.N(C,["verify-outputs",C/"export"],path,timeout=520)
        assert a.read(path)["overall_technical_status"]=="pass"
    with ThreadPoolExecutor(3) as pool:list(pool.map(lambda fn:fn(),[strict,outputs,validate_model]))

def pack():
    a.text(C/"manifest.q42.yaml",s.HEAD+json.dumps(dict(schema="yaml-ld-q42/v2",asset_id=a.IRI,
        assetId=a.IRI,strata={"L0":"Section-derived metric contours and signed tissue/fluid interfaces",
          "L1":"SKL2 five-stage hierarchy with executed continuously evaluated size channels",
          "L2":"Occupied somatic preparations and three isolated GA22 fluid representatives",
          "L3":"Molecular differentiation outside teaching scope","L4":"Embryonic and fetal allometry",
          "L5":"Population reference covariates, distribution and scope","L6":"L6QuantumPhysics"},
        clinicalDisposition="held-pending-qualified-review",allometricRosterOpenItems=0),indent=2)+"\n")
    entries=[]
    def keep(key,kind,source):
        assert source.is_file(),source
        entries.append((key,kind,source))
    keep(a.LEAF,"10d",PRIMARY)
    keep(a.FIELD,"sdfb",FIELD)
    charts=("primary","sagittal","thorax","abdomen","head",*a.LOCAL)
    for kind in charts:
        leaf,field=p.role(kind)
        if kind!="primary":
            keep("registered-sources/"+kind+".10d","10d",leaf)
            keep("registered-sources/"+kind+".sdfb","sdfb",field)
        keep("authoring/"+kind+".vibe","vibe",leaf.parent.parent/"source.vibe")
        for desc in (leaf.parent/"sections").glob("*.json"):
            keep("sections/"+desc.name,"json",desc)
    for key in ("element.q42",a.SLUG+".q42"):
        keep(key,"q42",C/key)
    for key in ("manifest.q42.yaml","element.n3","element.shacl.ttl","element.shex","authorship.n3",
                "partonomy-rules.n3","species.md","semantic-readback.json","geometry-review.json",
                "cut-proof.json","native-shapemap-controls.json","physical-allometry.json","ratio-predicate-map.json",
                "continuous-allometric-channels.json","retained-wave81-regional.json"):
        ext=Path(key).suffix
        keep("semantics/"+key,{".shex":"text",".md":"text"}.get(ext,ext[1:]),C/key)
    for key in ("author.py","proof.py","semantics.py","channels.py","screen.py","screen_native_surface.mjs",
                "native_shapes.py","release.py"):
        keep("authoring/"+key,"text",a.ROOT/key)
    growth=a.ROOT/"native-growth-channels-b"
    keep("authoring/native-growth-channels.vibe","vibe",growth/"source.vibe")
    for gauge in (growth/"export").rglob("*.10d"):
        keep("channel-witnesses/"+gauge.relative_to(growth/"export").as_posix(),"10d",gauge)
    for key in ("front-view-assumed.png","side-view-assumed.png","three-quarter-view-assumed.png","review-receipt.json"):
        keep("preview/"+key,"png" if key.endswith(".png") else "json",C/"preview"/key)
    keep("geometry/native-crossing-screen.json","json",a.ROOT/"geometry-selected/fast-triangle-crossings.json")
    source=s.HEAD.replace("# ","// ")+"let mut asset={files:[\n"+",\n".join(
        f'{{key:"{key}",kind:"{kind}",input:"input-{i}"}}' for i,(key,kind,_) in enumerate(entries))+"]};\n"
    assert len(entries)==len({key for key,_,_ in entries})
    a.text(C/"source.vibe",source)
    cmd=["produce","--profile","files","--quality-profile","production16","--source",C/"source.vibe",
         "--out",C/a.BUNDLE,"--export-dir",C/"export"]
    for i,(key,kind,path) in enumerate(entries):
        cmd.extend(("--input",f"input-{i}",kind,path))
    a.N(C,cmd,C/"native-package.log",timeout=480)
    for key,_,path in entries:
        assert a.pin(C/"export"/key)["sha256"]==a.pin(path)["sha256"],key

def handoff():
    physical=a.read(C/"cut-proof.json")["targets"]
    leaf=a.pin(C/"export"/a.LEAF)
    roles=dict(leaf=leaf,field=a.pin(C/"export"/a.FIELD),bundle=a.pin(C/a.BUNDLE),
               elementVault=a.pin(C/"element.q42"),structureVault=a.pin(C/(a.SLUG+".q42")))
    views={k:a.pin(C/"preview"/(f+"-view-assumed.png")) for k,f in
           (("front","front"),("side","side"),("threeQuarter","three-quarter"))}
    strict=a.pin(C/"strict"/a.BUNDLE,roles["bundle"]["sha256"])
    evidence=[a.pin(C/k) for k in ("geometry-review.json","cut-proof.json","semantic-readback.json",
          "physical-allometry.json","ratio-predicate-map.json","continuous-allometric-channels.json","retained-wave81-regional.json",
          "native-model-validation.json","native-shapemap-controls.json","native-output-verification.log","native-strict.log",
          "preview/review-receipt.json")]
    targets={}
    for key,r in physical.items():
        targets[r["iri"]]=dict(member="outputs/sections/"+r["member"],mode="enclosed",genuineLumenTriangles=r["trueTriangles"],
          nativeWallTriangles=r["wall"],excludedBoundaryTriangles=r["rawLumen"]-r["trueTriangles"],offTargetComponents=0,
          sourceSha256=r["source"]["sha256"],fieldSha256=r["field"]["sha256"],
          primarySha256=leaf["sha256"],sourceTranslationMetres=r["localToPrimaryTranslationM"],artifacts=evidence)
    planes={}
    for name,kind,plane in zip(a.EXACT,("sagittal","primary","thorax"),([1,0,0,0],[0,0,1,0],[0,1,0,0])):
        src,field=p.role(kind)
        desc=a.read(src.parent/"sections"/(name+".json"))
        planes[name]=dict(planeABCD=plane,member="outputs/sections/"+name+".json",
            sourceSha256=a.pin(src,desc["source_sha256"])["sha256"],fieldSha256=a.pin(field)["sha256"],
            reason="Five-stage exact comparison of occupied somatic morphology. All mixed positive pixels are neutral; scored GA22 fluid sources are separate.")
    prior=a.read(C/"retained-wave81-regional.json")
    regional={k:prior[k] for k in ("id","fileSha256","scope")}
    row=dict(job=a.JOB,assetId=a.IRI,producer=a.PRODUCER,mode="repaired",scope=s.SCOPE,openScope=s.OPEN,
             memberKey="outputs/"+a.LEAF,allometricRosterOpenItems=0,regionalDetail=regional,
             files=roles,strictHmc=strict,threeViews=views,reviewEvidence=evidence)
    sel=a.ROOT/"selection.json"
    a.write(sel,a.licensed(rows=[row]))
    claims=[*roles.values(),*views.values(),strict,*evidence,a.pin(sel),a.pin(C/"source.vibe")]
    claims.extend(a.pin(k) for k in (C/"export").rglob("*") if k.is_file())
    out=a.ROOT/"producer-handoff.json"
    a.write(out,a.licensed(job=a.JOB,assetId=a.IRI,producer=a.PRODUCER,memberKey="outputs/"+a.LEAF,
         primarySha256=leaf["sha256"],hmc=roles["bundle"],strictHmc=strict,reopenMatch=True,targetReviews=targets,planeReviews=planes,
         reviewEvidence=evidence,allometricRosterOpenItems=0,regionalDetail=regional,
         reviewedScope=[s.SCOPE],openScope=[s.OPEN],artifacts=list({k["path"]:k for k in claims}.values())))
    print(a.pin(out),a.pin(sel))

if __name__=="__main__":
    actions={"preview":preview,"pack":pack,"verify":verify,"handoff":handoff}
    for k in sys.argv[1:]:
        actions[k]()



