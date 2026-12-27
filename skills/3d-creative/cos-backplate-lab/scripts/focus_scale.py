"""Ideal thin-lens defocus diameter on a final unwarped image. Not an image filter."""
import math,json,argparse
from pathlib import Path
def estimate(width_px,sensor_mm,focal_mm,f_number,focus_m,depths_m):
    if type(width_px)!=int or width_px<=0:raise ValueError("Check width_px.")
    if not all(math.isfinite(x) and x>0. for x in (sensor_mm,focal_mm,f_number,focus_m)):
        raise ValueError("Use positive finite camera parameters.")
    f=float(focal_mm);s=1000.*focus_m
    if s<=f:raise ValueError("The focus plane must be farther than the focal length.")
    # With image distance v = f*z/(z-f), aperture A=f/N, and sensor at v(s),
    # C = A*abs(v(z)-v(s))/v(z) = f^2/(N*(s-f)) * abs(1-s/z).
    v3=width_px/float(sensor_mm)
    v_s=f*s/(s-f)
    v1=f/f_number
    v2=v3*f*f/(f_number*(s-f))
    v0=[]
    for m in depths_m:
        z=1000.*m
        if not math.isfinite(z)or z<=f:raise ValueError("The object plane must be beyond the focal length.")
        v_z=f*z/(z-f)
        d=v1*abs(v_z-v_s)/v_z*v3
        if not math.isclose(d,v2*abs(1.-s/z),rel_tol=1.e-8,abs_tol=1.e-9):raise ArithmeticError('Numerical range too extreme.')
        v0.append(dict(axial_depth_m=float(m),disk_diameter_px=round(d,5)))
    return dict(width_px=width_px,active_horizontal_gate_mm=sensor_mm,focal_length_mm=focal_mm,
        focus_axial_m=focus_m,f_number=f_number,aperture_mm=round(v1,5),infinity_diameter_px=round(v2,5),
        positions=v0,limits="Thin-lens geometric defocus only. No diffraction, lens aberrations, subject motion, demosaicing or resampling. Input distances must be positive camera-axis depths. These are disk diameters, not Gaussian radii.")
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path)
    ap.add_argument('--width-px',type=int,required=True)
    ap.add_argument('--gate-mm',type=float,required=True)
    ap.add_argument('--focal-mm',type=float,required=True)
    ap.add_argument('--f-number',type=float,required=True)
    ap.add_argument('--focus-m',type=float,required=True)
    ap.add_argument('--depths-m',type=float,nargs='+',required=True)
    a=ap.parse_args()
    info=estimate(a.width_px,a.gate_mm,a.focal_mm,a.f_number,a.focus_m,a.depths_m)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf8')as f:json.dump(info,f,ensure_ascii=False,indent=2)
    print(info['positions'])
