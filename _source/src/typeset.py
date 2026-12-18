import subprocess, pymupdf
from pathlib import Path

out = Path("out/tex")
out.mkdir(exist_ok=True, parents=True)
items = {
    "head": r"\textsc{Rocky Mountain Junior Science Contest}",
    "foot": r"\textit{page 12 of 12}",
    "main": r"\textbf{28.}\enspace Find the tension in string $A$.\hfill\quad\quad \textit{[1 mark]}",
    "choose": r"\textit{Choose the correct answer.}",
    "ban": r"\textbf{\textsf{NO CALCULATORS}}",
    "test": r"\textbf{28.}\enspace Find the tension in string $A$.",
    "mark": r"\textit{[1 mark]}",
    "free": r"$19.6\,\mathrm{N}$",
    "hand": r"$T_A = \, ?$",
    "basic": r"$\displaystyle T_A=mg=19.6\ \mathrm{N}$",
    "atwood": r"$\displaystyle T_A=\frac{2m_1m_2g}{m_1+m_2}$",
    "incline": r"$\displaystyle m_2\ddot{s}=m_2g\sin\theta-T_A$",
    "lag": r"$\displaystyle {d\over dt}{\partial\mathcal L\over\partial\dot q_j}-{\partial\mathcal L\over\partial q_j}=Q_j+\lambda{\partial f\over\partial q_j}$",
    "jet": r"$\displaystyle \dot m=-\rho C_d A(t)\sqrt{2gh(t)}$",
    "rlc": r"$\displaystyle L\ddot Q+R\dot Q+\frac{Q}{C}=-N\frac{d\Phi_B}{dt}$",
    "matrix": r"$\displaystyle \begin{bmatrix}\mathbf M(\mathbf q,t)&\mathbf J^{\mathsf T}\\[2pt]\mathbf J&\mathbf 0\end{bmatrix}\!\begin{bmatrix}\ddot{\mathbf q}\\\boldsymbol\lambda\end{bmatrix}=\begin{bmatrix}\mathbf F_{\rm em}+\mathbf F_{\rm jet}-\mathbf C\dot{\mathbf q}-\nabla V\\-\dot{\mathbf J}\dot{\mathbf q}\end{bmatrix}$",
    "dae": r"$\displaystyle T_A=\mathbf e_1^{\mathsf T}(\mathbf J\mathbf M^{-1}\mathbf J^{\mathsf T})^{-1}\left[\dot{\mathbf J}\dot{\mathbf q}+\mathbf J\mathbf M^{-1}(\mathbf F-\mathbf C\dot{\mathbf q}-\nabla V)\right]$",
    "show": r"\textit{Show all your work.}",
    "exact": r"\textit{Give your answer to 4 decimal places.}",
}
for i, number in enumerate([1, 2, 3, 4]):
    items["ans" + str(i)] = (
        r"\textbf{(" + chr(65 + i) + r")}\quad $19.600" + str(number) + r"\,\mathrm{N}$"
    )
for i, s in enumerate(
    [
        "Assume a massless string.",
        "Add a counterweight.",
        "Place it on an incline.",
        "The incline can move.",
        "Attach the trolley to two springs.",
        "Put the incline on another incline.",
        "The hanging mass is leaking.",
        "The waterwheel tilts the track.",
        "Connect an AC generator.",
        "Power the magnetic brake.",
        "Control the valve with a laser.",
        "The laser is a double pendulum.",
    ]
):
    items["part" + str(i)] = r"\textbf{(" + chr(i + 97) + r")}\enspace " + s
for k, v in dict(
    capA="A",
    gravity="g",
    m="m",
    kg=r"2\,\mathrm{kg}",
    capB="m_2",
    capM="M",
    a=r"\alpha",
    theta=r"\theta",
    speed=r"\vec v",
    N="N",
    capS="S",
    k1="k_1",
    k2="k_2",
    k3="k_3",
    T="T_A",
    fall="mg",
    x="x(t)",
    rho=r"\rho",
    h="h(t)",
    mt="m(t)",
    q="Q(t)",
    R="R",
    L="L",
    C="C",
    omega=r"\omega",
    E=r"\mathcal E(t)",
    I="I(t)",
    phi=r"\varphi",
    f="f",
    flux=r"\Phi_B",
    l1=r"\ell_1",
    l2=r"\ell_2",
    Bf=r"\vec B",
    s="s(t)",
    F=r"\vec F_B",
    dt=r"\Delta t",
    tau=r"\tau",
    V=r"V(t)",
    G="G",
    kt=r"\kappa",
    p="p",
    eta=r"\eta",
    one="m_1",
    mu=r"\mu",
    U=r"U",
    pm="+",
    nm="-",
).items():
    items[k] = "$" + v + "$"
rows = [
    r"\mathcal L=\tfrac12\dot{\mathbf q}^{\mathsf T}\mathbf M(\mathbf q)\dot{\mathbf q}-V(\mathbf q)+\lambda\,[\ell(\mathbf q)-\ell_0]",
    r"\rho(\partial_t\mathbf u+\mathbf u\cdot\nabla\mathbf u)=-\nabla p+\mu\nabla^2\mathbf u+\rho\mathbf g,\quad\nabla\cdot\mathbf u=0",
    r"\dot m=-\rho A C_d\sqrt{2gh},\quad\tau_{\rm jet}=-\dot m R(v_{\rm jet}-R\omega)",
    r"L\ddot Q+R\dot Q+C^{-1}Q=-N\dot\Phi_B,\quad\Phi_B=\int_S\mathbf B\cdot d\mathbf S",
    r"\nabla\times\mathbf B=\mu_0(\mathbf J+\epsilon_0\partial_t\mathbf E),\quad \nabla\times\mathbf E=-\partial_t\mathbf B",
    r"\mathbf F_{\rm em}=\int_\Omega(\rho_e\mathbf E+\mathbf J\times\mathbf B)\,dV,\quad \mathbf J=\sigma(\mathbf E+\mathbf v\times\mathbf B)",
    r"2\ell_1\ddot\theta_1+\ell_2\ddot\theta_2\cos\Delta+\ell_2\dot\theta_2^2\sin\Delta+2g_{\rm eff}\sin\theta_1=0",
    r"\ell_2\ddot\theta_2+\ell_1\ddot\theta_1\cos\Delta-\ell_1\dot\theta_1^2\sin\Delta+g_{\rm eff}\sin\theta_2=0",
    r"\delta\mathbf q(t)=\mathbf U(t,t_0)\delta\mathbf q(t_0),\qquad\dot{\mathbf U}=\mathbf Df(\mathbf q(t))\mathbf U",
    r"\det[\mathbf K-\omega^2\mathbf M+i\omega\mathbf C]=0,\qquad \mathbf K_{ij}=\partial_i\partial_jV",
    r"\dot{\mathbf x}=\mathbf f(\mathbf x,\mathbf u,t),\qquad\mathbf x=(s,\dot s,x,\dot x,\alpha,\dot\alpha,Q,I,\theta_1,\theta_2,\ldots)^{\mathsf T}",
    r"\mathbf r=\mathbf F-\nabla V-\mathbf C\dot{\mathbf q},\qquad\mathbf J\ddot{\mathbf q}=-\dot{\mathbf J}\dot{\mathbf q}",
]
for i, v in enumerate(rows):
    items["eq" + str(i)] = "$" + v + "$"
doc = (
    r"""\documentclass[multi=page,border=1pt]{standalone}
\usepackage{amsmath,amssymb}
\begin{document}
"""
    + "\n".join(r"\begin{page}" + s + r"\end{page}" for s in items.values())
    + "\n"
    + r"\end{document}"
)
(out / "text.tex").write_text(doc)
subprocess.run(["tectonic", "--chatter", "minimal", "text.tex"], cwd=out, check=True)
pdf = pymupdf.open(out / "text.pdf")
assert len(pdf) == len(items)
for k, page in zip(items, pdf):
    p = page.get_pixmap(matrix=pymupdf.Matrix(8, 8), alpha=True)
    p.save(str(out / (k + ".png")))
