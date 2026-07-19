# saas_pivot_sim.py — AI時代のSaaSピボット4戦略モンテカルロ
# 元記事: Slow Times「マルチプロダクト化はAI時代の進路である」の思考実験
import numpy as np

rng = np.random.default_rng(42)
N, YEARS = 20000, 5

# ============ EDIT HERE: あなたの会社に合わせて書き換える ============
DECAY_MU = 0.13   # 既存事業の年間侵食率。「業界のX%がT年で消える」なら 1-(1-X)**(1/T)
DECAY_SD = 0.05   # 侵食率の不確実性
STRATEGIES = {
    # p: 成功確率 / M: 成功時の5年後新事業ARR中央値(現在の全社ARR=1.0基準)
    # sigma: 成功時のばらつき / keep_core: 既存事業を残すか / drag: 二正面の追加侵食
    "A: AIレイヤー上乗せ":   dict(p=0.20, M=0.6, sigma=0.5, keep_core=1.0, drag=0.00),
    "B: 別チーム型":         dict(p=0.35, M=2.5, sigma=0.9, keep_core=1.0, drag=0.02),
    "C: フルピボット":       dict(p=0.30, M=4.0, sigma=1.1, keep_core=0.0, drag=0.00),
    "D: 現状維持":           dict(p=0.00, M=0.0, sigma=0.0, keep_core=1.0, drag=0.00),
}
SURVIVAL_LINE = 0.5  # 5年後ARRがこれを超えたら「生存」と見なす
# ====================================================================

def simulate(prm, decay_mu=DECAY_MU):
    decay = np.clip(rng.normal(decay_mu + prm["drag"], DECAY_SD, N), 0, 0.5)
    core = prm["keep_core"] * (1 - decay) ** YEARS
    if prm["p"] > 0:
        success = rng.random(N) < prm["p"]
        new = np.where(success,
                       rng.lognormal(np.log(prm["M"]), prm["sigma"], N),
                       rng.lognormal(np.log(0.05), 0.8, N))  # 失敗時の残骸収益
    else:
        new = np.zeros(N)
    return core + new

print(f"{'戦略':<16}{'生存率':>8}{'中央値':>8}{'P10':>7}{'P90':>7}{'期待値':>8}")
for name, prm in STRATEGIES.items():
    t = simulate(prm)
    print(f"{name:<16}{np.mean(t > SURVIVAL_LINE)*100:>7.1f}%"
          f"{np.median(t):>8.2f}{np.percentile(t,10):>7.2f}"
          f"{np.percentile(t,90):>7.2f}{t.mean():>8.2f}")

# 感度分析: 侵食率±20%でBの生存率がどう動くか
print("\n感度分析（戦略B, 侵食率±20%）:")
for dv in [DECAY_MU*0.8, DECAY_MU, DECAY_MU*1.2]:
    t = simulate(STRATEGIES["B: 別チーム型"], decay_mu=dv)
    print(f"  d={dv:.3f} → 生存率 {np.mean(t > SURVIVAL_LINE)*100:.1f}%")

# C対Bの期待値逆転点（解析解）
E_fail = np.exp(np.log(0.05) + 0.8**2/2)
b = STRATEGIES["B: 別チーム型"]; c = STRATEGIES["C: フルピボット"]
E_B = simulate(b).mean()
E_C_win = c["M"] * np.exp(c["sigma"]**2/2)
p_star = (E_B - E_fail) / (E_C_win - E_fail)
print(f"\nフルピボット(C)の期待値がBを上回る成功確率の閾値 p* = {p_star:.2f}")
