# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Native N3 and both Q42 readbacks for the physically measured atlas."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import author as a
from proof import role

D="http://purl.org/dc/terms/"
V="https://schema.qualiadb.org/medical-atlas#"
RDF="http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
LABEL="http://www.w3.org/2000/01/rdf-schema#label"
F="http://purl.org/sig/ont/fma/fma"
U="http://purl.obolibrary.org/obo/UBERON_"
HEAD="# Copyright (c) 2026 Timothy Charles Holborn\n# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/\n"
RIGHTS={D+"creator":"Timothy Charles Holborn",D+"rights":"Copyright (c) 2026 Timothy Charles Holborn",D+"license":"https://creativecommons.org/licenses/by-nc-nd/4.0/"}
SCOPE="Five physically scaled teaching stages at CS23, GA14, GA22, GA30 and GA40, with cranial, thoracic, abdominal and pelvic contours and bilateral limb station geometry. Separate exact native comparison planes, retained occupied tissues and three independently encased GA22 fluid representatives."
OPEN="Synthetic prenatal teaching morphology and modeled posture. Qualified clinical review, clinical/biometric use, image-reader validation and visitor-runtime acceptance remain pending. Independent fetal pelvimetry describes covariate-adjusted group contrasts. Individual sex estimation, adult pelvic categories and donor-specific growth predictions remain outside scope."
REFS={
    "carnegie":"https://pubmed.ncbi.nlm.nih.gov/20185898/",
    "cs23":"https://embryology.med.unsw.edu.au/embryology/index.php/1987_Developmental_Stages_In_Human_Embryos_-_Stage_23",
    "intergrowth":"https://pubmed.ncbi.nlm.nih.gov/25209488/",
    "hc-table":"https://intergrowth21.com/sites/default/files/2023-01/grow_fetal-ct_hc_table.pdf",
    "ac-table":"https://intergrowth21.com/sites/default/files/2023-01/grow_fetal-ct_ac_table.pdf",
    "fl-table":"https://intergrowth21.com/sites/default/files/2023-01/grow_fetal-ct_fl_table.pdf",
    "thorax":"https://pubmed.ncbi.nlm.nih.gov/3555087/",
    "pelvis":"https://www.nature.com/articles/s42003-024-06156-y",
}
RATIOS={
    "headOverCRL":("crownMentonMm","crownRumpMm","Straight crown-to-menton chord divided by crown-to-rump chord in the same pose."),
    "headOverCHL":("crownMentonMm","crownHeelMm","Straight crown-to-menton chord divided by crown-to-left-heel chord in the same pose."),
    "thoraxOverAbdomen":("thoracicCircumferenceMm","abdominalCircumferenceMm","Outer thoracic four-chamber teaching-level circumference divided by abdominal teaching-level circumference at each modeled stage."),
    "headOverAbdomen":("headCircumferenceMm","abdominalCircumferenceMm","Outer cranial teaching-level circumference divided by abdominal teaching-level circumference at each modeled stage."),
}
ONTS={
    "cs23":(("fma296970","Embryo@en"),),
    "ga14":(("fma63919","Fetus@en"),),
    "ga22":(("fma63919","Fetus@en"),),
    "ga30":(("fma63919","Fetus@en"),),
    "ga40":(("fma63919","Fetus@en"),),
    "ga22-craniospinal":(("fma9644","Cranial cavity@en"),("UBERON_0013411","cranial cavity")),
    "ga22-thoracic":(("fma7565","Thoracic cavity@en"),("UBERON_0002224","thoracic cavity")),
    "ga22-abdominopelvic":(("fma12266","Abdominal cavity@en"),("UBERON_0003684","abdominal cavity")),
    "urinary-bladder":(("fma15900","Urinary bladder@en"),("UBERON_0001255","urinary bladder")),
    "cerebral-lateral-ventricle":(("fma78448","Lateral ventricle@en"),("UBERON_0002285","telencephalic ventricle")),
    "left-ventricular-heart-chamber":(("fma7101","Left ventricle@en"),("UBERON_0002084","heart left ventricle")),
}

def query(vault,sparql):
    cmd=a.N(a.C,["sparql","--vault",vault,"--query",sparql,"--limit",600],timeout=150)
    return json.loads(cmd.stdout)["bindings"]

def prior_regional():
    root=Path("C:/github/anatomy")
    location=root/"working/medical-atlas/production-wave-81/active-release.json"
    dispatch=root/"working/medical-atlas/production-wave-83-dispatch/regional-sources.json"
    row=next(k for k in a.read(location)["jobs"] if k["job"]==a.JOB)
    expected="urn:qualia:anatomy:medical-atlas:development:fetal:human-prenatal-allometric-cranial-thoracic-pelvic-growth-series-ga14-ga24-ga38:r1"
    assert row["assetId"]==expected and expected in dispatch.read_text(encoding="utf-8")
    files={role:a.pin(root/k["path"],k["sha256"]) for role,k in row["files"].items()}
    assert len(files)==5
    reviews=[a.pin(root/k["path"],k["sha256"]) for k in row["reviews"]]
    a.write(a.C/"retained-wave81-regional.json",a.licensed(source=a.pin(location),wave83Dispatch=a.pin(dispatch),
                id=expected,fileSha256=files["leaf"]["sha256"],scope=row["scope"],openScope=row["openScope"],
                canonicalFiles=files,reviewChain=reviews,historyMarker="read-only predecessor; current five-stage primary separately authored"))

def run():
    a.C.mkdir(exist_ok=True)
    prior_regional()
    data=set()
    def add(s,p,o,link=False):
        if not p.startswith("http"): p=V+p
        data.add((s,p,"<"+o+">" if link else json.dumps(str(o),ensure_ascii=False)))
    for p,o in RIGHTS.items(): add(a.IRI,p,o,p==D+"license")
    add(a.IRI,RDF,V+"PrenatalAllometryAsset",True)
    add(a.IRI,LABEL,"Five-stage metric prenatal growth allometry")
    add(a.IRI,"engineeringScope",SCOPE)
    add(a.IRI,"sourceLimitations",OPEN)
    add(a.IRI,"clinicalStatus","held-pending-qualified-review")
    add(a.IRI,"allometricRosterOpenItems",0)
    for k,v in REFS.items(): add(a.IRI,D+"references",v,True)
    add(a.IRI,"nativeMeasurementReceiptSha256",a.pin(a.C/"physical-allometry.json")["sha256"])
    add(a.IRI,"nativeGrowthCurveReceiptSha256",a.pin(a.C/"continuous-allometric-channels.json")["sha256"])
    add(a.IRI,"regionalPriorReceiptSha256",a.pin(a.C/"retained-wave81-regional.json")["sha256"])
    add(a.IRI,"regionalPriorAsset",a.read(a.C/"retained-wave81-regional.json")["id"],True)
    add(a.IRI,"normativeThoracicAbdominalContext","PMID 3555087: reported approximately 0.89 in 576 normal observations between GA16 and GA40. CS23 and GA14 model comparisons lie outside that study window.")
    add(a.IRI,"fetalPelvimetricContext","Kanahashi et al.: 72 fetal MRI specimens, 34 male and 38 female, CRL 50–225 mm. Adjusted mean AP inlet 8.4 vs 8.8 mm (female vs male); subpubic angle 68.1 vs 64.0 degrees. Age, CRL and group distributions constrain interpretation.")
    add(a.IRI,"fluidBoundaryScope","Craniospinal, cardiopulmonary and abdominopelvic envelopes retain tissue. Scored positive signed points identify right lateral ventricular CSF, left ventricular blood and bladder urine respectively.")
    for node,parent,length in a.rig():
        add(a.IRI,"hasNativeRigNode",node,True)
        if parent is not None:add(node,"nativeSkL2Parent",a.rig()[parent][0],True)
        add(node,"nativeRestLengthMetres",round(length*.001,8))
    physical=a.read(a.C/"cut-proof.json")
    subsets=("cerebral-lateral-ventricle","left-ventricular-heart-chamber","urinary-bladder")
    for i,(key,row) in enumerate(physical["targets"].items()):
        node=a.iri(row["member"].removesuffix(".json"))
        target=row["iri"]
        anatomicalRole=subsets[a.LOCAL[key][2]]
        add(a.IRI,"hasCompoundTarget",target,True)
        add(a.IRI,"hasRegisteredSection",node,True)
        add(target,"hasDistinctAnatomicalSubtarget",a.iri(anatomicalRole),True)
        add(node,"individuallyQualifies",target,True)
        add(target,"compartmentOccupancy",{"cranial":"right-lateral-ventricular-csf","thoracic":"left-cardiac-ventricular-blood","visceral":"urinary-bladder-urine"}[key])
        for pred,value in (
            ("genuineLumenTriangles",row["trueTriangles"]),("nativeWallTriangles",row["wall"]),
            ("planeABCD",a.q(row["planeABCD"])),("sourceTranslationMetres",a.q(row["localToPrimaryTranslationM"])),
            ("nativeSourceSha256",row["source"]["sha256"]),("nativeFieldSha256",row["field"]["sha256"]),
        ):
            add(node,pred,value)
    for key,layout,plane in zip(a.EXACT,("sagittal","primary","thorax"),([1,0,0,0],[0,0,1,0],[0,1,0,0])):
        node=a.iri(key)
        add(a.IRI,"hasExactMorphologySection",node,True)
        add(node,"planeABCD",a.q(plane))
        add(node,"nativeSourceSha256",a.pin(role(layout)[0])["sha256"])
    for row in a.read(a.C/"physical-allometry.json")["stages"]:
        node=a.iri(row["stage"])
        add(a.IRI,"hasGrowthStage",node,True)
        add(node,LABEL,row["stage"].upper())
        add(node,"ageConvention",row["ageConvention"])
        for key,(num,den,definition) in RATIOS.items():
            add(node,key,format(row[key],".10f"))
            add(node,num,format(row[num],".8f"))
            add(node,den,format(row[den],".8f"))
            add(V+key,"landmarkDefinition",definition)
            add(V+key,"numeratorMetric",V+num,True)
            add(V+key,"denominatorMetric",V+den,True)
        for part,measurement in row["limbSegments"].items():
            add(a.iri(row["stage"]+"_"+part),"nativeShaftLengthMm",format(measurement["lengthMm"],".7f"))
        for key in ("modelIliopubicWidthMm","modelSacropubicDistanceMm","nativeModelPubicArchAngleDegrees"):
            add(node,key,format(row["pelvis"][key],".7f"))
    vocab=Path("C:/github/ontology/biomedical")
    sources={"fma":vocab/"FMA/fma.q42","uberon":vocab/"uberon/uberon.q42"}
    def check(x):
        node,code,label=x
        key="fma" if code.startswith("fma") else "uberon"
        ref=(F+code[3:]) if key=="fma" else (U+code[7:])
        labels=[r["?o"] for r in query(sources[key],f"SELECT ?o WHERE {{ <{ref}> <{LABEL}> ?o . }}")]
        assert label in labels,(node,code,label,labels)
        pred=key+"BroaderTerminologicalCorrespondence"
        return dict(subject=a.iri(node),predicate=V+pred,object=ref,sourceLabel=label)
    with ThreadPoolExecutor(6) as pool:
        ont=list(pool.map(check,[(n,*x) for n,items in ONTS.items() for x in items]))
    for x in ont:add(x["subject"],x["predicate"],x["object"],True)
    def dump(rows):
        return HEAD+"".join(f"<{s}> <{p}> {o} .\n" for s,p,o in sorted(rows))
    a.text(a.C/"element.n3",dump(data))
    a.text(a.C/"authorship.n3",dump(x for x in data if x[1] in RIGHTS))
    presence={"hasCompoundTarget":3,"hasRegisteredSection":3,"hasExactMorphologySection":3,
              "hasGrowthStage":5,"hasNativeRigNode":len(a.rig())}
    shape=HEAD+f"@prefix sh: <http://www.w3.org/ns/shacl#> .\n@prefix atlas: <{V}> .\n"
    shape+="atlas:PrenatalAllometryShape a sh:NodeShape ; sh:targetClass atlas:PrenatalAllometryAsset ; sh:property "+", ".join(f"atlas:P_{k}" for k in presence)+" .\n"
    for pred,n in presence.items():
        shape+=f"atlas:P_{pred} a sh:PropertyShape ; sh:path atlas:{pred} ; sh:minCount {n} ; sh:maxCount {n} ; sh:nodeKind sh:IRI .\n"
    a.text(a.C/"element.shacl.ttl",shape)
    a.text(a.C/"element.shex",HEAD+f"PREFIX atlas: <{V}>\n<PrenatalAllometry> {{ "+" ; ".join(f"atlas:{k} IRI {{{v}}}" for k,v in presence.items())+" }\n")
    a.text(a.C/"partonomy-rules.n3",HEAD+f"@prefix atlas: <{V}> .\n{{ ?a atlas:hasCompoundTarget ?b . ?b atlas:hasDistinctAnatomicalSubtarget ?c . }} => {{ ?a atlas:containsScoredFluidRepresentative ?c . }} .\n")
    a.text(a.C/"species.md",HEAD+"# Homo sapiens\n\n"+SCOPE+"\n\n"+OPEN+"\n")
    metrics={a.iri(stage):{V+k:{"field":k,"numerator":n,"denominator":d,"definition":definition}
                           for k,(n,d,definition) in RATIOS.items()} for stage in a.STAGES}
    a.write(a.C/"ratio-predicate-map.json",a.licensed(stages=metrics,source=a.pin(a.C/"physical-allometry.json")))
    def seal(vault):
        a.N(a.C,["compile","--source",a.C/"element.n3","--out",vault,"--format","n3"],a.C/(vault.stem[:12]+"-compile.log"),timeout=220)
        counts={}
        for pred in {*RIGHTS,*[x["predicate"] for x in ont],*[V+k for k in presence],*[V+k for k in RATIOS],
                     *[V+p for v in RATIOS.values() for p in v[:2]],V+"genuineLumenTriangles",V+"compartmentOccupancy",
                     V+"landmarkDefinition",V+"ageConvention"}:
            exp={(x,o[1:-1] if o.startswith("<") else json.loads(o)) for x,p,o in data if p==pred}
            got={(x["?s"],x["?o"]) for x in query(vault,f"SELECT ?s ?o WHERE {{ ?s <{pred}> ?o . }}")}
            assert exp==got,(pred,exp-got,got-exp)
            counts[pred]=len(got)
        return dict(vault=a.pin(vault),exactNativeProjectionCounts=counts)
    with ThreadPoolExecutor(2) as pool:
        probes=list(pool.map(seal,(a.C/"element.q42",a.C/(a.SLUG+".q42"))))
    a.write(a.C/"semantic-readback.json",a.licensed(nativeVaults=probes,rights=RIGHTS,vocabularyReferences=ont,
                vocabularyVaults={k:a.pin(p) for k,p in sources.items()},allometricRosterOpenItems=0))

if __name__=="__main__":
    run()
