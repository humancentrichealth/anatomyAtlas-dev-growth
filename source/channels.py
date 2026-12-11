# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Execute native continuous SKL2 landmark channels using measured stage knots."""
from math import isclose
import author as a

def run():
    stages=a.read(a.C/"physical-allometry.json")["stages"]
    times=[r["curveKnotObstetricWeekApproximation"] for r in stages]
    channel_sets={
        "longitudinal": ("crownMentonMm","crownRumpMm","crownHeelMm"),
        "circumferences":("headCircumferenceMm","thoracicCircumferenceMm","abdominalCircumferenceMm"),
        "pelvic-landmarks":("modelIliopubicWidthMm","modelSacropubicDistanceMm","nativeModelPubicArchAngleDegrees"),
    }
    rows=a.HEADER.copy()
    refs={}; expected={}; channel_data={}
    for j,(group,keys) in enumerate(channel_sets.items()):
        vals=[[r.get(k,r["pelvis"].get(k)) for k in keys] for r in stages]
        strips=[dict(name=stages[i]["stage"]+"-to-"+stages[i+1]["stage"],start_time=times[i],end_time=times[i+1],
                     weight=1,blend_mode="replace",start_val=vals[i],end_val=vals[i+1],transition="linear") for i in range(4)]
        channel_data[group]=dict(metrics=keys,nativeStrips=strips)
        for i,strip in enumerate(strips):
            for k,f in enumerate((0,.25,.5,.75,1)):
                start,end=strip["start_time"],strip["end_time"]
                age=start+(end-start)*f
                var=f"channel_{j}_{i}_{k}"
                # The evaluator result is kept in an ordinary data resource for native replay.
                rows.append(a.invoke(var,"kinetics.evaluate_nla_channelbag",a.q(dict(strips=strips,eval_time=age))
                                     .replace('"strips":','strips:').replace('"eval_time":','eval_time:').replace(
                                      '"name":','name:').replace('"start_time":','start_time:').replace('"end_time":','end_time:').replace(
                                      '"weight":','weight:').replace('"blend_mode":','blend_mode:').replace('"start_val":','start_val:').replace(
                                      '"end_val":','end_val:').replace('"transition":','transition:')))
                gauges=[]
                for axis in range(3):
                    m=f"{var}_m_{axis}"
                    z=.005*axis
                    lower=a.q([[0,0,z],[.001,0,z],[0,0,z+.001]])
                    upper="["+",".join(f'[{x},{var}.evaluated_value[{axis}]*0.001,{zz}]'
                                     for x,zz in ((0,z),(.001,z),(0,z+.001)))+"]"
                    rows.append(a.invoke(m,"manifold.loft",f'{{sections:[{lower},{upper}],interpolation:"linear",caps:true}}'))
                    gauges.append((m,"bone"))
                a.group(rows,var+"_readout",gauges)
                fn=f"{group}/{i}-{k}.10d"
                refs[fn]=var+"_readout.container_10d"
                expected[fn]=[x+(y-x)*f for x,y in zip(vals[i],vals[i+1])]
    root=a.ROOT/"native-growth-channels-b"
    out=a.A["run_native_source"](root,a.A["file_bank"](rows,refs))
    check={}
    for key,values in expected.items():
        mesh=a.A["mesh_surface"](out/key)
        observed=[]
        for axis in range(3):
            pts=[p for face in mesh for p in face if abs(p[2]-.005*axis)<.00101]
            observed.append(1000*(max(p[1] for p in pts)-min(p[1] for p in pts)))
        assert all(isclose(x,y,abs_tol=.009) for x,y in zip(observed,values)),(key,observed,values)
        check[key]=dict(output=a.pin(out/key),nativeGaugeReadout=observed,expectedChannelReadout=values)
    a.write(a.C/"continuous-allometric-channels.json",a.licensed(source=a.pin(root/"source.vibe"),
        nativeBundle=a.pin(root/"source-leaf.hmc"),metricUnit="millimetres; pubic arch angle in degrees",
        channels=channel_data,witnesses=check,
        scope="Linearly evaluated independent anatomical size channels on the named SKL2-stage registry. Intermediate interpolation is a teaching trajectory; no single-subject life history, skin morph, or population prediction is assigned."))

if __name__=="__main__":
    run()
