"""2変数BVAR(12)・符号制約による需要/供給のヒストリカル分解
Giannone-Lenza-Primiceri(2015)型の階層事前分布(ミネソタ+係数和)、推計は2019年12月まで"""
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.stats import gamma

P = 12

def _design(Y, dates, dums, p=P):
    T = len(Y)
    X = np.hstack([Y[p - l:T - l] for l in range(1, p + 1)])
    D = np.array([[float(str(d) == m) for m in dums] for d in dates[p:]]).reshape(T - p, len(dums))
    return Y[p:], np.hstack([X, np.ones((T - p, 1)), D])

def _gam(mode, sd):
    k = (2 + mode**2 / sd**2 + np.sqrt((4 + mode**2 / sd**2) * mode**2 / sd**2)) / 2
    return k, np.sqrt(sd**2 / k)

def _post(y, x, lam, mu, psi, y0, p=P):
    """共役事後分布と対数周辺尤度(定数除く)。係数和はダミー観測で入れる"""
    n = y.shape[1]; k = x.shape[1]; d = n + 2
    om = np.full(k, 1e6)
    for l in range(1, p + 1):
        om[(l - 1) * n:l * n] = lam**2 / l**2 / psi
    b = np.zeros((k, n)); b[:n] = np.eye(n)
    yd = np.diag(y0 / mu); xd = np.zeros((n, k)); xd[:, :n * p] = np.tile(yd, (1, p))
    def ml(Y, X):
        A = X.T @ X + np.diag(1 / om)
        Bh = np.linalg.solve(A, X.T @ Y + b / om[:, None])
        E = Y - X @ Bh; db = Bh - b
        S = np.diag(psi) + E.T @ E + (db / om[:, None]).T @ db
        T = len(Y)
        from scipy.special import multigammaln
        v = (-n / 2 * (np.log(om).sum() + np.linalg.slogdet(A)[1]) + d / 2 * np.log(psi).sum()
             - (T + d) / 2 * np.linalg.slogdet(S)[1] + multigammaln((T + d) / 2, n))
        return v, A, Bh, S, T + d
    full = ml(np.vstack([y, yd]), np.vstack([x, xd]))
    return full[0] - ml(yd, xd)[0], full

def run(df, start, dums=(), end_est='2019-12', ndraw=40000, seed=1, H=2, batch=4000):
    df = df.loc[start:]
    L = 100 * np.log(df.values); dates = df.index
    ne = list(dates.astype(str)).index(end_est) + 1
    y, x = _design(L[:ne], dates[:ne], dums)
    n = 2
    psi = []
    for i in range(n):
        xi = np.column_stack([x[:, i::n][:, :P], x[:, n * P:]])
        e = y[:, i] - xi @ np.linalg.lstsq(xi, y[:, i], rcond=None)[0]
        psi.append(e.var(ddof=xi.shape[1]))
    psi = np.array(psi); y0 = L[:P].mean(0)
    gl, gm = _gam(.2, .4), _gam(1, 1)
    f = lambda t: -(_post(y, x, *np.exp(t), psi, y0)[0]
                    + gamma.logpdf(np.exp(t[0]), gl[0], scale=gl[1]) + gamma.logpdf(np.exp(t[1]), gm[0], scale=gm[1]))
    o = min((minimize(f, np.log(s), method='Nelder-Mead') for s in ([.2, 1], [.6, .3])), key=lambda r: r.fun)
    lam, mu = np.exp(o.x)
    _, (_, A, Bh, S, v) = _post(y, x, lam, mu, psi, y0)
    Lc = np.linalg.cholesky(np.linalg.inv(A)); Ls = np.linalg.cholesky(np.linalg.inv(S))
    rng = np.random.default_rng(seed)
    F = L[ne:]; h = len(F); k = x.shape[1]
    keep = []; fc = []; irfs = []; tried = 0
    for _ in range(ndraw // batch):
        W = Ls @ rng.standard_normal((batch, n, int(v)))
        Sig = np.linalg.inv(W @ W.transpose(0, 2, 1)); C = np.linalg.cholesky(Sig)
        B = Bh + Lc @ rng.standard_normal((batch, k, n)) @ C.transpose(0, 2, 1)
        Q, R = np.linalg.qr(rng.standard_normal((batch, n, n)))
        Q = Q * np.sign(np.einsum('bii->bi', R))[:, None, :]
        G = C @ Q                                  # G[:,変数,ショック] 0=需要,1=供給
        G = G * np.sign(G[:, 0, :])[:, None, :]    # どちらも生産を押し上げる向き
        lagB = B[:, :n * P].reshape(batch, P, n, n).transpose(0, 1, 3, 2)  # [b,lag,eq,var]
        irf = [G]
        for s in range(1, 37):
            irf.append(sum(lagB[:, l] @ irf[s - 1 - l] for l in range(min(s, P))))
        irf = np.stack(irf, 1); r = irf[:, :H + 1]
        ok = ((r[:, :, 0, 0] > 0) & (r[:, :, 1, 0] > 0) & (r[:, :, 0, 1] > 0) & (r[:, :, 1, 1] < 0)).all(1)
        tried += batch
        B, G, lagB = B[ok], G[ok], lagB[ok]; m = ok.sum()
        # 実績を使った1期先残差 → 構造ショック → 伝播
        c = B[:, n * P]
        hist = [np.repeat(L[ne - 1 - l][None], m, 0) for l in range(P)]
        fcst = []; con = np.zeros((m, h, n, n))
        Gi = np.linalg.inv(G)
        for t in range(h):
            pr = c + sum(np.einsum('bij,j->bi', lagB[:, l], L[ne + t - 1 - l]) for l in range(P))
            eps = np.einsum('bij,bj->bi', Gi, F[t] - pr)
            con[:, t] = G * eps[:, None, :] + sum(lagB[:, l] @ con[:, t - 1 - l] for l in range(min(t, P)))
            z = c + sum(np.einsum('bij,bj->bi', lagB[:, l], hist[l]) for l in range(P))
            hist = [z] + hist[:-1]; fcst.append(z)
        keep.append(con); fc.append(np.stack(fcst, 1)); irfs.append(irf[ok])
    con = np.concatenate(keep); fc = np.concatenate(fc)
    yy = con.copy(); yy[:, 12:] -= con[:, :-12]                 # 前年比への寄与
    fyy = fc.copy(); fyy[:, 12:] -= fc[:, :-12]; fyy[:, :12] -= L[ne - 12:ne]
    act = L[ne:] - L[ne - 12:len(L) - 12]
    err = np.abs((act[None] - fyy) - yy.sum(-1)).max()
    idx = dates[ne:]
    return dict(idx=idx, yy=yy, act=act, fyy=fyy, lam=lam, mu=mu, acc=len(con), tried=tried, err=err,
                irf=np.concatenate(irfs), lev=con, cols=list(df.columns))

def summ(r):
    m = r['yy'].mean(0); out = {}
    for i, v in enumerate(['生産', '物価']):
        out[v + '_需要'] = m[:, i, 0]; out[v + '_供給'] = m[:, i, 1]
        out[v + '_予測とのズレ'] = m[:, i].sum(-1); out[v + '_前年比'] = r['act'][:, i]
        out[v + '_予測'] = r['fyy'][:, :, i].mean(0)
    return pd.DataFrame(out, index=r['idx'])
