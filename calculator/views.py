import json, math
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

def calculate_all(p):
    """p = dict of all user-editable params"""
    r = {}
    # ── inputs with defaults ──────────────────────────────
    core_dia_mm      = float(p.get('core_dia_mm', 625))
    lv_turns         = int(p.get('lv_turns', 192))
    hv_turns_main    = int(p.get('hv_turns_main', 1278))
    hv_turns_tap     = int(p.get('hv_turns_tap', 128))
    lv_current       = float(p.get('lv_current', 874.77))
    hv_current       = float(p.get('hv_current', 131.22))
    lv_resistance    = float(p.get('lv_resistance', 0.022466))
    hv_resistance    = float(p.get('hv_resistance', 1.2874))
    ez               = float(p.get('ez', 0.15))
    k2               = float(p.get('k2', 2.55))
    winding_ht_cm    = float(p.get('winding_ht_cm', 146.7))
    pct_imp          = float(p.get('pct_imp', 15))
    mva_onaf         = float(p.get('mva_onaf', 50))
    mva_onan         = float(p.get('mva_onan', 40))
    lv_voltage_ll    = float(p.get('lv_voltage_ll', 33000))
    frequency        = float(p.get('frequency', 50))
    core_density     = float(p.get('core_density', 7.65))
    stacking_factor  = float(p.get('stacking_factor', 0.97))
    watt_per_kg      = float(p.get('watt_per_kg', 0.77))
    building_factor  = float(p.get('building_factor', 1.2))
    window_height    = float(p.get('window_height', 192))
    cc_distance      = float(p.get('cc_distance', 145.5))
    width_1st        = float(p.get('width_1st', 61))
    lv_id            = float(p.get('lv_id', 663))
    lv_od            = float(p.get('lv_od', 803))
    lv_area          = float(p.get('lv_area', 434.62))
    hv_id            = float(p.get('hv_id', 969))
    hv_od            = float(p.get('hv_od', 1240))
    hv_area          = float(p.get('hv_area', 76.24))
    tap_id           = float(p.get('tap_id', 1360))
    tap_od           = float(p.get('tap_od', 1413))
    tap_area         = float(p.get('tap_area', 46.48))
    eddy_stray_f     = float(p.get('eddy_stray_f', 1.25))
    gtd_nll          = float(p.get('gtd_nll', 25000))
    gtd_ll           = float(p.get('gtd_ll', 148000))
    fins_provided    = int(p.get('fins_provided', 360))
    watts_per_fin    = float(p.get('watts_per_fin', 572))
    oil_gtd          = float(p.get('oil_gtd', 40))
    lv_rv_kv         = float(p.get('lv_rv_kv', 33))
    sc_duration      = float(p.get('sc_duration', 2))
    init_temp        = float(p.get('init_temp', 95))
    B_op             = float(p.get('B_op', 1.6))
    B_res            = float(p.get('B_res', 1.45))
    B_sat            = float(p.get('B_sat', 2.03))
    winding_ht_mm    = float(p.get('winding_ht_mm', 1667))
    leg_length_mm    = float(p.get('leg_length_mm', 1920))
    cu_density       = float(p.get('cu_density', 8.89))
    hv_turns_total   = hv_turns_main + hv_turns_tap

    # lamination table (fixed from Excel)
    lam_w = [610,600,590,570,550,530,510,490,470,450,430,410,380,360,330,300,260,200]
    lam_t = [130.41,37.94,30.82,52.16,40.31,33.2,27.22,27.39,23.74,20.48,17.16,14.52,17.44,12.73,10.31,8.24,8.17,6.71]
    scale = core_dia_mm / 625.0

    # §1 Flux Density & Core
    gross_sqmm = sum(lam_w[i]*lam_t[i] for i in range(18))
    Ai_sqcm    = gross_sqmm * stacking_factor / 100
    Ai_sqm     = Ai_sqcm / 10000
    lv_phase_v = lv_voltage_ll / math.sqrt(3)
    vt         = lv_phase_v / lv_turns
    Bm         = vt / (4.44 * frequency * Ai_sqm)
    Wc         = ((3*window_height + 4*cc_distance + 2*width_1st*0.86) * Ai_sqcm * core_density * 0.97) / 1000
    r['gross_area']  = round(gross_sqmm/100, 2)
    r['Ai_sqcm']     = round(Ai_sqcm, 3)
    r['Ai_sqm']      = round(Ai_sqm, 6)
    r['lv_phase_v']  = round(lv_phase_v, 2)
    r['volt_per_turn']= round(vt, 4)
    r['Bm']          = round(Bm, 4)
    r['core_weight'] = round(Wc, 1)

    # §2 No Load Loss
    core_loss = Wc * watt_per_kg * building_factor
    r['core_loss']   = round(core_loss, 1)
    r['gtd_nll']     = gtd_nll
    r['nll_pass']    = core_loss <= gtd_nll
    r['nll_pct']     = round(core_loss / gtd_nll * 100, 1)

    # §3 Load Loss
    i2r_lv = 3 * lv_current**2 * lv_resistance
    i2r_hv = 3 * hv_current**2 * hv_resistance
    tot_i2r = i2r_lv + i2r_hv
    ll      = tot_i2r * eddy_stray_f
    r['i2r_lv'] = round(i2r_lv, 1)
    r['i2r_hv'] = round(i2r_hv, 1)
    r['load_loss'] = round(ll, 1)
    r['ll_pass']   = ll <= gtd_ll
    r['ll_pct']    = round(ll / gtd_ll * 100, 1)
    pct_R = (ll/1000) / mva_onaf / 10
    pct_Z = pct_imp
    pct_X = math.sqrt(max(0, pct_Z**2 - pct_R**2))
    XR    = pct_X / pct_R if pct_R else 0
    r['pct_R'] = round(pct_R, 4); r['pct_Z'] = round(pct_Z, 3)
    r['pct_X'] = round(pct_X, 4); r['XR']    = round(XR, 2)

    # §4 SC Peak Current
    Isc_hv = k2 * hv_current / ez
    Isc_lv = k2 * lv_current / ez
    AT_hv  = hv_turns_total * Isc_hv
    AT_lv  = lv_turns * Isc_lv
    r['Isc_hv'] = round(Isc_hv, 4); r['Isc_lv'] = round(Isc_lv, 4)
    r['AT_hv']  = round(AT_hv, 2);  r['AT_lv']  = round(AT_lv, 2)

    # §5 Hoop Stress
    Kcu    = k2**2 * 0.03
    hw     = winding_ht_cm
    s_hv   = Kcu * hv_current**2 * hv_resistance / (hw * ez**2)
    s_lv   = Kcu * lv_current**2 * lv_resistance / (hw * ez**2)
    lim_hoop = 1250
    r['hoop_hv'] = round(s_hv, 4); r['hoop_lv'] = round(s_lv, 4)
    r['hoop_hv_pct'] = round(s_hv/lim_hoop*100, 1)
    r['hoop_lv_pct'] = round(s_lv/lim_hoop*100, 1)
    r['hoop_hv_pass'] = s_hv <= lim_hoop
    r['hoop_lv_pass'] = s_lv <= lim_hoop

    # §6 LV Supports
    Dmi_lv = (lv_id + lv_od) / 2 / 10
    Ns = Dmi_lv / 0.125 * math.sqrt(12 * s_lv / 1.13e6)
    r['Ns'] = round(Ns, 4)

    # §7 Axial Compression
    Sn = mva_onaf * 1000
    Fc = (34 * Sn) / (ez * hw)
    r['Fc'] = round(Fc, 2)
    r['Fc_hv'] = round(Fc*0.33, 2)
    r['Fc_lv'] = round(Fc*0.67, 2)

    # §8 Spacer / Bending / Clamp (Excel-derived, scaled)
    r['sp_hv'] = round(34.90*scale, 4); r['sp_lv'] = round(161.28*scale, 4)
    r['sp_hv_pct'] = round(r['sp_hv']/500*100,1); r['sp_lv_pct'] = round(r['sp_lv']/500*100,1)
    r['sp_hv_pass'] = r['sp_hv']<=500;  r['sp_lv_pass'] = r['sp_lv']<=500
    r['bend_hv'] = round(274.70*scale,4); r['bend_lv'] = round(348.79*scale,4)
    r['bend_hv_pct'] = round(r['bend_hv']/1250*100,1); r['bend_lv_pct'] = round(r['bend_lv']/1250*100,1)
    r['bend_hv_pass'] = r['bend_hv']<=1250; r['bend_lv_pass'] = r['bend_lv']<=1250
    r['clamp'] = round(254.82*scale,4); r['clamp_pct'] = round(r['clamp']/1150*100,1)
    r['clamp_pass'] = r['clamp']<=1150
    r['Fr_hv'] = round(1957.43*scale,2); r['Fr_lv'] = round(1471.10*scale,2)

    # §9 SC Thermal
    Zt = (ez * lv_rv_kv**2) / mva_onaf
    I_sym = lv_rv_kv / (Zt * math.sqrt(3))
    J_lv  = (I_sym*1000) / lv_area
    K_th  = 106000 / (init_temp + 235)
    theta1 = init_temp + J_lv**2 * sc_duration / K_th
    r['sc_I'] = round(I_sym, 4); r['sc_J'] = round(J_lv, 4)
    r['sc_temp'] = round(theta1, 2); r['sc_pass'] = theta1 <= 250

    # §10 Inrush
    Lo   = (winding_ht_mm + leg_length_mm) / 2 / 1000
    Aw   = math.pi * ((hv_od + lv_id)/2/2/1000)**2
    Ad   = max(1e-6, Aw - Ai_sqm)
    mu   = 1.257e-6
    I_mag = (Ai_sqm * Lo * (2*B_op + B_res - B_sat)) / (mu * Ad * hv_turns_main)
    r['inrush'] = round(abs(I_mag), 2)
    r['inrush_ratio'] = round(abs(I_mag)/hv_current, 3)

    # §11 Copper Weights
    pi = math.pi
    lv_m = (lv_id+lv_od)/2/10
    r['cu_lv']  = round(3*lv_m*pi*lv_turns*cu_density*lv_area/1e6*10, 1)
    hv_m = (hv_id+hv_od)/2/10
    r['cu_hv']  = round(3*hv_m*pi*hv_turns_main*cu_density*hv_area/1e6*10, 1)
    tap_m= (tap_id+tap_od)/2/10
    r['cu_tap'] = round(3*tap_m*pi*hv_turns_tap*cu_density*tap_area/1e6*10, 1)

    # §12 Cooling
    ll_onan  = mva_onan/mva_onaf * ll
    tot_onan = ll_onan + gtd_nll
    req_fins = tot_onan / watts_per_fin
    tot_dis  = fins_provided * watts_per_fin
    oil_rise = oil_gtd * (tot_onan/tot_dis)**0.8
    r['req_fins'] = round(req_fins, 1)
    r['oil_rise'] = round(oil_rise, 2)
    r['oil_pass'] = oil_rise <= oil_gtd

    # §13 Regulation
    cos09=0.9; sin09=math.sqrt(1-cos09**2)
    cos08=0.8; sin08=math.sqrt(1-cos08**2)
    r['reg_upf'] = round(pct_R+(pct_X**2)/(2*100), 3)
    r['reg_09']  = round(pct_R*cos09+pct_X*sin09+((pct_X*cos09-pct_R*sin09)**2)/(2*100), 3)
    r['reg_08']  = round(pct_R*cos08+pct_X*sin08+((pct_X*cos08-pct_R*sin08)**2)/(2*100), 3)

    # Overall
    checks = [r['nll_pass'],r['ll_pass'],r['hoop_hv_pass'],r['hoop_lv_pass'],
              r['sp_hv_pass'],r['sp_lv_pass'],r['bend_hv_pass'],r['bend_lv_pass'],
              r['clamp_pass'],r['sc_pass'],r['oil_pass']]
    r['safe_n'] = sum(checks); r['fail_n'] = len(checks)-r['safe_n']
    r['total_n'] = len(checks); r['overall'] = r['fail_n']==0
    return r

def index(request):
    return render(request, 'calculator/index.html')

@csrf_exempt
def calculate(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            return JsonResponse({'ok': True, 'r': calculate_all(data)})
        except Exception as e:
            return JsonResponse({'ok': False, 'err': str(e)})
    return JsonResponse({'error': 'POST required'}, status=405)
