"""Red string A, constrained moving ramp and an optically gated water turbine.
The drawing uses pixels, radians and seconds, with positive y down.
"""

import numpy as np
from math import sin, cos, atan2, pi, hypot, exp, sqrt

DUR = 25.0
HZ = 240


def clamp(v):
    return min(1, max(0, v))


def ease(t, a, b):
    u = clamp((t - a) / (b - a))
    return u * u * (3 - 2 * u)


def add(p, x, y, a=0):
    return (p[0] + x * cos(a) - y * sin(a), p[1] + x * sin(a) + y * cos(a))


def geom(angle, q, s):
    # A wedge with two wheels rides on the hinged girder.
    O = (683, 554)
    C = add(O, q, -53, angle)
    P = add(add(C, 187, -234, angle), 0, -75, angle - 0.53)
    return C, P, add(P, -s, 35, angle - 0.53)


def build():
    dt = 1 / HZ
    # crank, armature angular speed, circuit charge & current
    phase, speed, Q, I = 0, 3.5, 0, 0
    y, dy = 188, 0
    q, v = 0, 0
    s, w = 215, 0
    h, wave, dh = 121, 0, 0
    a, b, u, r = 1.62, -1.0, 2, -2.1
    frames = []
    last_y = 188
    tank = 376
    vt = 0
    gate = 0.8
    for k in range(int(HZ * DUR) + 1):
        t = k * dt
        las = ease(t, 16.8, 17.08)
        jet = ease(t, 10.2, 10.55)
        magnet = ease(t, 14.4, 14.77)
        # Two finite rods with moving origin, using the two-link Lagrange equations.
        acc = -74 * (y - 184) - 2.6 * dy + 640 * sin(7.44 * t) + 390 * sin(phase * 2.4)
        dy += dt * acc
        y += dy * dt
        if k == round(16.8 * HZ):
            a, b, u, r = -0.58, -1.23, 2.8, -1.0
        g = 3100 - acc
        c = cos(a - b)
        sn = sin(a - b)
        aa = (-g * (2 * sin(a) - sin(b) * c) - sn * (r * r * 67 + u * u * 69 * c)) / (
            69 * (2 - c * c)
        )
        bb = (sn * (2 * u * u * 69 + 2 * g * cos(a) + r * r * 67 * c)) / (
            67 * (2 - c * c)
        )
        u += dt * (aa - 0.16 * u)
        r += dt * (bb - 0.16 * r)
        a += u * dt
        b += r * dt
        # A gimballed emitter follows the angle of the second link.
        z = add((492, y), 69 * sin(a), 69 * cos(a))
        tip = add(z, 67 * sin(b), 67 * cos(b))
        spot = 272 + 90 * sin(b + 0.23)
        gate += dt * 16 * (0.68 + las * 0.31 * sin(b + 0.23) - gate)
        # Head falls; pressure modulated by the optical gate. Water imparts torque.
        flow = gate * sqrt(h / 121)
        h = max(25, h - dt * jet * 9.4 * flow)
        speed += dt * (
            jet * (16.5 * flow - 1.25 * speed - 0.18 * I * cos(phase * 2))
            + (1 - jet) * (3.5 - speed)
        )
        phase += dt * speed
        # Driven series RLC, back EMF from the moving permanent magnet.
        emf = magnet * (61 * cos(2 * phase) * speed / 7 - 0.021 * v)
        I += dt * (emf - 5.9 * I - 176 * Q)
        Q += dt * I
        theta = ease(t, 8.7, 9.12) * (0.154 + 0.131 * ease(t, 11.7, 12.1) * sin(phase))
        # Moving block, spring-loaded cart and reaction on the track.
        ds = (
            -45 * (s - 210)
            - 1.34 * w
            + 865 * cos(6.5 * t)
            + 480 * sin(y * 0.05)
            + 99 * I
        )
        dv = (
            -48 * q
            - 1.27 * v
            + 1390 * sin(5.6 * t)
            + 1850 * sin(theta)
            - 0.37 * ds
            + I * 270
        )
        w += dt * ds
        v += dt * dv
        s += dt * w
        q += dt * v
        if abs(q) > 74:
            q = np.sign(q) * 74
            v *= -0.72
        if not 93 < s < 336:
            s = min(336, max(93, s))
            w *= -0.74
        xcart = q * ease(t, 5.7, 6.05)
        C, P, B = geom(theta, xcart, s)
        # Eliminate the left hanging length via the reeving constraint.
        # Tangent lengths and the turn around the moving corner sheave.
        dist = hypot(P[0] - 850, P[1] - 82)
        beta = atan2(P[1] - 82, P[0] - 850)
        length = dist + s + 35 * (pi + theta - 0.53)
        yy = y if t >= 5.7 else 184
        before = tank
        tank = 353 - (length - 422) - 2 * (yy - 184)
        stop = min(456, max(244, tank))
        if tank != stop:
            s += tank - stop
            w = -0.55 * w
            tank = stop
            C, P, B = geom(theta, xcart, s)
        vt0 = vt
        vt = (tank - before) / dt
        # Free surface mode driven by trolley motion and vertical tank acceleration.
        dh += dt * (
            -85 * wave
            - 2.6 * dh
            + 0.35 * dv
            + 0.065 * max(-9000, min(9000, (vt - vt0) / dt))
        )
        wave += dt * dh
        if k % 4 == 0:
            frames.append(
                dict(
                    t=t,
                    y=yy,
                    z=z,
                    tip=tip,
                    spot=spot,
                    gate=gate,
                    h=h,
                    wave=wave,
                    phase=phase,
                    speed=speed,
                    i=I,
                    charge=Q,
                    emf=emf,
                    theta=theta,
                    s=s,
                    q=xcart,
                    C=C,
                    P=P,
                    B=B,
                    tank=tank,
                )
            )
    return frames


if __name__ == "__main__":
    f = build()
    for t1, t2 in [(4.2, 11.7), (11.7, 16.8), (16.8, 22.6)]:
        print(t1)
        for key in ["y", "z", "tip", "i", "wave", "P", "B", "tank", "speed", "s", "q"]:
            v = np.array([x[key] for x in f[round(60 * t1) : round(60 * t2)]])
            print(key, v.min(0).round(2), v.max(0).round(2))
