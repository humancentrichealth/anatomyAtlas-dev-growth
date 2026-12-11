# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Five physically scaled prenatal teaching stages, with native registered cuts."""
from math import cos, sin, tau, dist, hypot, sqrt
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json
import runpy
import sys

ROOT = Path(__file__).resolve().parent
P = ROOT.parents[1]
A = runpy.run_path(str(P / "anatomy-wave67/found-field-topology-r2/author.py"))
A["native"].__globals__["HERE"] = ROOT
N, pin, write, text, licensed = (A[key] for key in ("native", "pin", "write_json", "write_text", "licensed"))
read=lambda p:json.loads(p.read_text(encoding="utf-8-sig"))
C=ROOT/"canonical"
W62 = P / "anatomy-wave62/dev-growth-allometry-r1"
W82 = P / "anatomy-wave82/sense-chemical-olfactory-tongue-r3"
JOB = "DEV-GROWTH"
PRODUCER = "w83-p7-dev-growth-allometric-continuum"
SLUG = "human-prenatal-to-perinatal-allometric-cranial-thoracic-abdominopelvic-and-limb-proportion-growth-continuum-cs23-ga14-ga22-ga30-ga40-skl2"
IRI = "urn:qualia:anatomy:medical-atlas:development:fetal:" + SLUG + ":r2"
LEAF, FIELD, BUNDLE = (SLUG + ext for ext in (".10d", ".sdfb", ".hmc"))
TARGETS = ("allometric-craniospinal-growth-continuum-lumen", "allometric-thoracic-cardiopulmonary-continuum-lumen",
           "allometric-abdominopelvic-visceral-continuum-lumen")
EXACT = ("midsagittal-five-stage-allometric-growth-series", "coronal-craniosomatic-proportion-continuum",
         "axial-thoracic-versus-abdominal-circumference-series")
HEADER = ["// Copyright (c) 2026 Timothy Charles Holborn",
          "// CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/",
          'requires [capability("capability.invoke")];']
COLORS = dict(skin=(.68,.43,.34), brain=(.59,.47,.59), heart=(.58,.20,.25), bladder=(.70,.49,.35),
              lung=(.58,.35,.45), liver=(.43,.23,.21), bone=(.84,.73,.56))
# Teaching dimensions in mm. Later cuts measure these realized, faceted profiles independently.
# age coordinate, trunk length, cranial height, HC, TC, AC, femoral diaphysis, tibia, humerus, forearm
STAGES = {
    "cs23": (57/7+2, 15, 14, 46, 30, 33, 4.6, 3.5, 4.6, 3.6),
    "ga14": (14, 48, 46, 97.9, 71.734, 80.6, 13.1, 11.7, 13.4, 11.8),
    "ga22": (22, 115, 71, 196.3, 150.944, 169.6, 36.7, 31.5, 35, 30),
    "ga30": (30, 159, 97, 278.4, 225.882, 253.8, 55.5, 48.1, 53, 46),
    "ga40": (40, 226, 116, 333.9, 311.322, 349.8, 72.1, 63.5, 65, 57),
}
PANEL = dict(zip(STAGES, (-273., -218., -122., 29., 237.)))
FOCUS = "ga22"
LOCAL = {"cranial": ("brain", "csf", 0), "thoracic": ("heart", "blood", 1), "visceral": ("bladder", "urine", 2)}
N_RING = 56

def iri(k):
    return IRI + "#" + k.replace("_", "-")

def q(value):
    return json.dumps(value, separators=(",", ":"))

def invoke(key, op, args):
    return f'let {key} = capability.invoke("hypermedia.{op}",{args});'

def ring(y, x, z, rx, rz, n=N_RING, wave=.0, face=.0, phase=0):
    result = []
    for i in range(n):
        angle = tau*i/n
        s, c = sin(angle), cos(angle)
        f = 1 + wave*cos(4*angle+phase)
        result.append((x+rx*c*f, y, z+rz*(s*f+face*max(0,s)**28)))
    return result

def loft(rows, name, sections, flip=False):
    points = [[[round(v*.001,10) for v in p] for p in (reversed(r) if flip else r)] for r in sections]
    rows.append(invoke(name, "manifold.loft", f'{{sections:{q(points)},interpolation:"linear",samples:2,caps:true}}'))

def group(rows, key, parts):
    body = ",".join(f'{{key:"{k}",mesh:{k},color:{q([*COLORS[c],1])},roughness:0.66,shading:"smooth"}}' for k,c in parts)
    rows.append(invoke(key,"manifold.sweep_assembly_profile",f'{{title:"Prenatal allometric teaching charts",parts:[{body}]}}'))

def calibrated(y, x, z, circumference, aspect, **kw):
    test = ring(y,x,z,1,aspect,**kw)
    power = circumference/sum(dist(a,b) for a,b in zip(test,test[1:]+test[:1]))
    return ring(y,x,z,power,aspect*power,**kw)

def body(stage):
    _, trunk, head, hc, tc, ac, *_ = STAGES[stage]
    young = stage == "cs23"
    outlines = []
    for y, circum, aspect, ap, wave in (
        (0,.48*ac,.70,-.068,.01),(.025,.60*ac,.74,-.067,.02),(.08,.72*ac,.72,-.066,.035),
        (.165,.77*ac,.73,-.071,.055),(.255,.87*ac,.86,-.025,.025),
        (.40,ac,.93,.0,.019),(.52,.975*ac,.91,-.018,.020),(.63,.948*ac,.96,-.032,.02),
        (.725,tc,.79,-.035,.025),(.815,.98*tc,.69,-.047,.039),(.86,.82*tc,.70,-.049,.04),
        (.915,.60*tc,.83,-.035,.024),(.975,.45*tc,.94,-.013,.02),(1,.435*tc,.96,.0,.012),
    ):
        contour=calibrated(y*trunk,0,ap*ac,circum,aspect,wave=wave)
        if .52 <= y <= .86:
            shoulder_wall=(.123+.16*max(0,.725-y))*tc
            contour=[(max(-shoulder_wall,min(shoulder_wall,x)),v,z) for x,v,z in contour]
            if y==.725:
                # Preserve the measured TC after introducing the finite shoulder seat.
                lo, hi = .9, 1.55
                center=ap*ac
                for _ in range(35):
                    f=(lo+hi)*.5
                    trial=[(x,v,center+(z-center)*f) for x,v,z in contour]
                    length=sum(dist(a,b) for a,b in zip(trial,trial[1:]+trial[:1]))
                    if length<tc: lo=f
                    else: hi=f
                contour=trial
        outlines.append(contour)
    for y, circum, aspect, ap, face in (
        (.045,.49,.96,.005,.16),(.12,.54,1.07,.028,.24),(.20,.66,1.19,.036,.10),
        (.28,.77,1.23,.032,.28),(.33,.83,1.19,.023,.47),(.39,.90,1.14,.008,.19),
        (.50,1,1.16,-.013,.036),(.61,.995,1.12,-.029,.005),(.73,.92,1.06,-.034,0),
        (.83,.78,1.02,-.036,0),(.91,.61,.99,-.036,0),(.963,.42,.96,-.036,0),(.991,.21,.94,-.035,0),
        (1,.035,.90,-.034,0),
    ):
        bend = max(0,1-abs(y-.28)/.50) * (hc*.09 if young else hc*.015)
        outlines.append(calibrated(trunk+y*head,0,ap*hc+bend,circum*hc,aspect,wave=.014,face=face))
    return outlines

def curve(centers, n=28):
    """Transport each section in a slanting coronal basis fixed to the AP axis."""
    result = []
    for i, (p, r1, r2) in enumerate(centers):
        a = centers[max(0,i-1)][0]
        b = centers[min(i+1,len(centers)-1)][0]
        tx, ty, tz = (v-u for u,v in zip(a,b))
        # Project the stable left/right reference into the normal section.
        ln = hypot(tx,ty)
        u = (-ty/ln,tx/ln,0)
        v = (0,0,1)
        result.append([tuple(p[k]+u[k]*r1*cos(a)+v[k]*r2*sin(a) for k in range(3))
                       for a in (tau*j/n for j in range(n))])
    return result

def limbs(stage):
    _, t, _, _, tc, ac, fem, tib, hum, fore = STAGES[stage]
    out = {}
    for sign, side in ((-1,"right"),(1,"left")):
        def point(x,y,z):
            return (sign*x,y,z)
        # The long bone marks lie at the actual modeled segment ends within the flesh contour.
        hip = point(ac*.035,0,-.066*ac)
        knee = point(hip[0]*sign+fem*.22,hip[1]-fem*.88,hip[2]+fem*.421)
        ankle = point(knee[0]*sign+tib*.08,knee[1]-tib*.91,knee[2]-tib*.407)
        heel = point(ankle[0]*sign,ankle[1]-.075*tib,ankle[2]-.13*tib)
        toes = point(ankle[0]*sign+.06*tib,ankle[1]-.27*tib,ankle[2]+.32*tib)
        shoulder = point(tc*.123,t*.79,-.041*ac)
        rise_x=.58*hum
        elbow = point(tc*.123+rise_x,shoulder[1]-sqrt(hum*hum-rise_x*rise_x-(.18*hum)**2),shoulder[2]+.18*hum)
        wrist = point(abs(elbow[0])+.115*fore,elbow[1]-sqrt(1-.115**2-.48**2)*fore,elbow[2]+.48*fore)
        hand = point(abs(wrist[0])-.05*fore,wrist[1]-.34*fore,wrist[2]+.07*fore)
        interp=lambda a,b,p:tuple(v+(w-v)*p for v,w in zip(a,b))
        for label, knots, widths in (
            ("leg",(hip,interp(hip,knee,.37),interp(hip,knee,.72),knee,interp(knee,ankle,.35),
                    interp(knee,ankle,.74),ankle,heel,toes),
             ((.215,.22),(.235,.24),(.19,.193),(.153,.157),(.159,.16),(.116,.117),(.092,.084),(.108,.09),(.084,.043))),
            ("arm",(shoulder,point(tc*.123+.25*hum,shoulder[1]-.060*hum,shoulder[2]),interp(shoulder,elbow,.64),elbow,
                    interp(elbow,wrist,.38),interp(elbow,wrist,.75),wrist,interp(wrist,hand,.50),hand),
             ((.155,.172),(.171,.164),(.145,.135),(.122,.120),(.113,.108),(.098,.081),(.077,.062),(.106,.059),(.086,.035))),
        ):
            length = fem if label == "leg" else hum
            rr=curve([(p,a*length,b*length) for p,(a,b) in zip(knots,widths)])
            if label=="leg":
                rr[0]=ring(0,hip[0],hip[2],min(ac*.026,fem*.17),min(ac*.041,fem*.21),28)
            else:
                rr[0]=[(shoulder[0],shoulder[1]+sign*min(t*.022,hum*.095)*cos(v),
                       shoulder[2]+min(tc*.032,hum*.13)*sin(v)) for v in (tau*j/28 for j in range(28))]
            out[f"{side}_{label}"] = (rr, "skin", True)
        # Independent ossified shaft witnesses model ends, leaving epiphyseal cartilage occupied by flesh.
        for label,a,b in (("femur",hip,knee),("tibia",knee,ankle),("humerus",shoulder,elbow),("radius-ulna",elbow,wrist)):
            length = dist(a,b)
            if label=="humerus":
                a=point(tc*.123+.19*hum,shoulder[1]-.081*hum,shoulder[2])
            knots = tuple(interp(a,b,v) for v in (.055,.13,.27,.52,.74,.87,.945))
            radii = (.024,.044,.041,.039,.042,.045,.023)
            out[f"{side}_{label}"] = (curve([(p,length*r,length*r*.9) for p,r in zip(knots,radii)],20), "bone", True)
    return out

def organic(y,x,z,h,rx,rz,count=48,bias=0.):
    profile = ((-1,.09),(-.94,.38),(-.81,.63),(-.59,.81),(-.32,.94),(0,1),
               (.26,.987),(.52,.87),(.75,.70),(.90,.47),(1,.10))
    return [ring(y+s*h,x+s*rx*bias,z+s*rz*.12,rx*r,rz*r,count,.021,0,s) for s,r in profile]

def organ_parts(stage):
    _,t,h,hc,tc,ac,*_ = STAGES[stage]
    n=24 if stage=="cs23" else 64
    early=.032*hc if stage=="cs23" else 0
    return {
        "brain":(organic(t+.60*h,0,-.014*hc+early,h*.236,hc*.105,hc*.104,n,-.04),"brain",False),
        "csf":(organic(t+.58*h,-.033*hc,-.024*hc+early,h*.174,hc*.020,hc*.059,n,.07),"brain",True),
        "opposite_csf":(organic(t+.58*h,.033*hc,-.024*hc+early,h*.174,hc*.020,hc*.059,n,-.07),"brain",True),
        "heart":(organic(t*.675,.012*tc,.033*tc,t*.106,tc*.055,tc*.060,64,-.18),"heart",False),
        "blood":(organic(t*.675,.026*tc,.038*tc,t*.055,tc*.020,tc*.036,n,-.21),"heart",True),
        "lung_left":(organic(t*.732,.080*tc,-.072*tc,t*.103,tc*.025,tc*.037,48,-.19),"lung",False),
        "lung_right":(organic(t*.735,-.082*tc,-.070*tc,t*.110,tc*.027,tc*.038,48,.13),"lung",False),
        "liver":(organic(t*.455,-.022*ac,.021*ac,t*.109,ac*.089,ac*.082,48,.23),"liver",False),
        "bladder":(organic(t*.180,0,-.006*ac,t*.052,ac*.034,ac*.031,n,-.02),"bladder",False),
        "urine":(organic(t*.181,0,-.005*ac,t*.034,ac*.023,ac*.020,n,-.02),"bladder",True),
    }

def pelvic(stage, comparison=0):
    """Paired iliopubic cartilage landmarks, with a separate neutral comparison."""
    _,t,_,_,_,ac,*_ = STAGES[stage]
    x=ac*.060
    ap=ac*.036*(1+comparison*.045)
    z=-ac*.079
    y=t*.148
    result={}
    for s,side in ((-1,"right"),(1,"left")):
        bar=[((s*x*.62,y+t*.085,z-ap*.75),ac*.010,ac*.009),
             ((s*x*.97,y+t*.05,z-ap*.53),ac*.012,ac*.010),
             ((s*x,y,z),ac*.011,ac*.009),
             ((s*x*.79,y-t*.031,z+ap*.53),ac*.009,ac*.008),
             ((s*x*.15,y-t*.065,z+ap),ac*.0055,ac*.0055)]
        result[side+"_iliopubic_rim"]=(curve(bar,28),"bone",True)
    result["sacral_promontory"]=(organic(y+t*.004,0,z-ap,t*.035,ac*.023,ac*.012,28),"bone",False)
    return result

def transform(stage, layout, point):
    x,y,z = point
    if layout == "coronal":
        return x+PANEL[stage],y,z
    if layout == "sagittal":
        return x,y,z+PANEL[stage]
    if layout in ("thorax", "abdomen", "head"):
        _,t,h,*_ = STAGES[stage]
        station = {"thorax":.725*t,"abdomen":.40*t,"head":t+.5*h}[layout]
        return x+PANEL[stage],y-station,z
    return point

def model(layout, stages=STAGES, structure="whole"):
    rows=HEADER.copy()
    draw=[]; sample=[]; anatomy={}
    for stage in stages:
        parts = {"somatic_outline":(body(stage),"skin",False), **limbs(stage), **organ_parts(stage), **pelvic(stage)}
        for role,(rings,color,flip) in parts.items():
            if structure!="whole" and role not in LOCAL[structure][:2]:
                continue
            name=(stage+"_"+role).replace("-","_")
            rr=[[transform(stage,layout,p) for p in r] for r in rings]
            loft(rows,name,rr,flip)
            anatomy[name]=rr
            draw.append((name,color))
            if structure!="whole" or role in ("somatic_outline","right_arm","left_arm","right_leg","left_leg","csf","opposite_csf","blood","urine"):
                sample.append((name,color))
    return rows,draw,sample,anatomy

def stage_path(kind):
    return ROOT / ("native-i-" + kind)

def seal(rows, key, group_id, base_id, res, padding, target):
    args=f'mesh:{group_id}.mesh,base_10d:{base_id}.container_10d,wall_iri:"{iri("occupied-tissue")}",lumen_iri:"{target}",resolution:{res},padding:{padding},narrow_band_voxels:4.0'
    rows.append(invoke(key,"manifold.seal_sdf_brick_10d","{"+args+"}"))

def focus_plane(kind):
    _,t,h,*_ = STAGES[FOCUS]
    station = {"cranial":t+.58*h,"thoracic":t*.675,"visceral":t*.181}[kind]
    return [0,1,0,-station*.001]

def rig():
    joints=[(IRI,None,0)]
    for stage,(_,t,h,hc,tc,ac,fem,tib,hum,fore) in STAGES.items():
        base=len(joints)
        joints.append((iri(stage),0,t+h))
        for name,length in (("craniospinal",h),("thoracic",t*.23),("abdominopelvic",t*.44),
                            ("left-femur",fem),("right-femur",fem),("left-tibia",tib),("right-tibia",tib),
                            ("left-humerus",hum),("right-humerus",hum),("left-forearm",fore),("right-forearm",fore)):
            joints.append((iri(stage+"-"+name),base,length))
        if stage==FOCUS:
            joints.extend((iri(mark),base+i+1,(h,t,t)[i]*.1) for i,mark in enumerate(TARGETS))
    return joints

def produce(kind):
    if kind in LOCAL:
        rows,parts,_,_=model("local",(FOCUS,),kind)
        group(rows,"subject",parts)
        seal(rows,"sealed","subject","subject",48,.001,iri(TARGETS[LOCAL[kind][2]]))
        plane=focus_plane(kind)
        name={"cranial":"ga22-right-lateral-cerebral-ventricle-axial",
              "thoracic":"ga22-left-cardiac-ventricular-blood-pool-axial",
              "visceral":"ga22-urinary-bladder-fluid-axial"}[kind]
    else:
        layout="coronal" if kind in ("primary","witness") else kind
        rows,parts,sample,_=model(layout)
        group(rows,"subject",parts)
        if kind=="witness":
            return A["run_native_source"](stage_path(kind),A["file_bank"](rows,{"full-witness.10d":"subject.container_10d"}))
        if kind=="primary":
            group(rows,"occupancy",sample)
            seal(rows,"sealed","occupancy","subject",56,.003,iri("mixed-fluid-apertures-unassigned"))
            j=",".join(f'{{iri:"{ref}"{"" if parent is None else ",parent:"+str(parent)},swing_twist_rad:[0,0,0,0],bone_length_m:{length*.001},observation_method:0,epistemic_tier:6,confidence_q8:151}}'
                       for ref,parent,length in rig())
            rows.append(invoke("rig","kinetics.compile_skl2_rig",f'{{source:sealed.asset,joints:[{j}]}}'))
            name,plane=EXACT[1],[0,0,1,0]
        else:
            group(rows,"occupancy",sample)
            seal(rows,"sealed","occupancy","subject",56,.003,iri("mixed-fluid-apertures-unassigned"))
            name,plane={
                "sagittal":(EXACT[0],[1,0,0,0]),
                "thorax":(EXACT[2],[0,1,0,0]),
                "abdomen":("axial-five-stage-abdominal-reference-series",[0,1,0,0]),
                "head":("axial-five-stage-head-circumference-series",[0,1,0,0]),
            }[kind]
    target="rig.container_10d" if kind=="primary" else "sealed.asset"
    rows.append(invoke("cut","manifold.configure_interactive_cutaway",f'{{source:{target},plane_abcd:{q(plane)}}}'))
    refs={(LEAF if kind=="primary" else kind+".10d"):target,
          (FIELD if kind=="primary" else kind+".sdfb"):"sealed.field",
          "sections/"+name+".json":"cut.descriptor"}
    return A["run_native_source"](stage_path(kind),A["file_bank"](rows,refs))

if __name__=="__main__":
    choices=sys.argv[1:] or ["witness","primary","sagittal","thorax","abdomen","head",*LOCAL]
    with ThreadPoolExecutor(max_workers=min(4,len(choices))) as pool:
        for key,value in zip(choices,pool.map(produce,choices)):
            print(key,value,flush=True)
