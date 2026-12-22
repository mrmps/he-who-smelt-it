// Staggered finite-volume model. SI units, x right, y away from doors, z up.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
using Field = vector<float>;
using Flow = array<Field, 3>;
using Kernel = vector<pair<int, double>>;
double sq(double x) { return x * x; }
struct Rider {
    double x, y, h, angle;
};
struct Port {
    int cell, face, axis;
    double speed;
    bool door;
};
struct Grid {
    double h, ach, watts, diff, door, vol, duration, jet, gasHeat, spin, end, maxdt;
    int nx, ny, nz, N, source;
    vector<Rider> riders;
    int d[3];
    vector<int> cells, red, black, faces[3];
    vector<Port> ports;
    Field air, inv, rhs, p, T, C, work, stage, heating, grad;
    Flow u, v;
    Kernel release, noses[6];
    double escaped = 0, added = 0, divmax = 0, divrms = 0, net = 0, courant = 0;
    int steps = 0;
    int id(int x, int y, int z) { return x + y * d[1] + z * d[2]; }
    int body(double x, double y, double z) {
        int owner = -1;
        for (int k = 0; k < int(riders.size()); ++k) {
            auto r = riders[k];
            double a = cos(r.angle), b = sin(r.angle), X = (x - r.x) * a + (y - r.y) * b,
                   Y = -(x - r.x) * b + (y - r.y) * a, Z = z * 1.75 / r.h;
            bool inside =
                (sq(X / .102) + sq((Y + .018) / .113) + sq((Z - 1.615) / .135) < 1) ||
                (Z > 1.39 && Z < 1.57 && sq(X) + sq(Y) < sq(.075)) ||
                (Z > .77 && Z < 1.465 && sq(X / (Z > 1.27 ? .209 : .174)) + sq(Y / .13) < 1) ||
                (Z > .71 && Z < 1.425 && sq((abs(X) - .211) / .054) + sq(Y / .067) < 1) ||
                (Z < .87 && sq((abs(X) - .095) / .079) + sq(Y / .093) < 1) ||
                (Z < .095 && abs(abs(X) - .095) < .07 && abs(Y + .045) < .143);
            if (inside) {
                if (owner >= 0)
                    throw runtime_error("passengers intersect");
                owner = k;
            }
        }
        return owner;
    }
    void normalize(Kernel &w) {
        double sum = 0;
        for (auto a : w)
            sum += a.second;
        if (sum <= 0)
            throw runtime_error("empty kernel");
        for (auto &a : w)
            a.second /= sum;
    }
    Grid() {
        int n;
        cin >> h >> ach >> watts >> diff >> door >> vol >> duration >> jet >> gasHeat >> spin >>
            end >> maxdt >> source >> n;
        riders.resize(n);
        for (auto &r : riders)
            cin >> r.x >> r.y >> r.h >> r.angle;
        if (!cin || n > 6 || source >= n || (source < 0 && n))
            throw runtime_error("bad input");
        nx = lround(2 / h);
        ny = lround(1.65 / h);
        nz = lround(2.5 / h);
        d[0] = 1;
        d[1] = nx + 2;
        d[2] = (nx + 2) * (ny + 2);
        N = (nz + 2) * d[2];
        for (auto f : {&air, &inv, &rhs, &p, &T, &C, &work, &stage, &heating, &grad})
            f->resize(N);
        for (auto &f : u)
            f.resize(N);
        v = u;
        vector<int> solid(N, -1), supply, out, low, high;
        vector<Kernel> shells(n);
        for (int k = 1; k <= nz; k++)
            for (int j = 1; j <= ny; j++)
                for (int i = 1; i <= nx; i++) {
                    int l = id(i, j, k);
                    double x = (i - .5) * h, y = (j - .5) * h, z = (k - .5) * h;
                    solid[l] = body(x, y, z);
                    if (solid[l] >= 0)
                        continue;
                    cells.push_back(l);
                    air[l] = 1;
                    ((i + j + k) % 2 ? red : black).push_back(l);
                    if (k == nz && abs(x - nx * h / 2) < .351 && abs(y - ny * h / 2) < .251)
                        supply.push_back(l);
                    if ((i == 1 || i == nx) && z < .201)
                        out.push_back(l);
                    if (j == 1 && abs(x - nx * h / 2) < .5 && z < 2.1)
                        (z < 1.05 ? low : high).push_back(l);
                    for (int a = 0; a < n; a++) {
                        auto r = riders[a];
                        double dx = sin(r.angle), dy = -cos(r.angle);
                        double dist =
                            sq(x - r.x - dx * .16) + sq(y - r.y - dy * .16) + sq(z - r.h * .925);
                        if (dist < sq(.095))
                            noses[a].push_back({l, exp(-dist / (2 * sq(.043)))});
                    }
                    auto r = n ? riders[source] : Rider{nx * h / 2, ny * h / 2, nz * h / 2, 0};
                    double s = sq(x - r.x + (n ? .196 : 0) * sin(r.angle)) +
                               sq(y - r.y - (n ? .196 : 0) * cos(r.angle)) +
                               sq(z - (n ? r.h * .49 : r.h));
                    if (s < sq(.128))
                        release.push_back({l, exp(-s / (2 * sq(.045)))});
                }
        normalize(release);
        for (int a = 0; a < n; a++)
            normalize(noses[a]);
        for (int l : cells) {
            int deg = 0;
            for (int a = 0; a < 3; a++) {
                int b = d[a];
                if (air[l - b])
                    faces[a].push_back(l);
                for (int m : {l - b, l + b}) {
                    deg += int(air[m]);
                    if (solid[m] >= 0)
                        shells[solid[m]].push_back({l, 1});
                }
            }
            if (!deg)
                throw runtime_error("isolated air cell");
            inv[l] = 1.f / deg;
        }
        for (auto &w : shells) {
            normalize(w);
            for (auto [l, f] : w)
                heating[l] += watts * f / (1206 * h * h * h);
        }
        double Q = ach * nx * ny * nz * h / 3600; // volume flow divided by face area
        for (int l : supply)
            ports.push_back({l, l + d[2], 2, -Q / supply.size(), false});
        for (int l : out) {
            bool right = l % d[1] == nx;
            ports.push_back({l, l + int(right), 0, (right ? Q : -Q) / out.size(), false});
        }
        for (int l : low)
            ports.push_back({l, l, 1, .18 / (h * h * low.size()), true});
        for (int l : high)
            ports.push_back({l, l, 1, -.18 / (h * h * high.size()), true});
    }
    void boundaries(double t) {
        double ramp = door < 0 ? 0 : clamp(min(t - door, door + 6 - t), 0., 1.);
        net = 0;
        for (auto b : ports) {
            float s = b.speed * (b.door ? ramp : 1);
            u[b.axis][b.face] = s;
            net += (b.cell == b.face ? -s : s) * h * h;
        }
    }
    float divergence(int l) {
        return u[0][l + 1] - u[0][l] + u[1][l + d[1]] - u[1][l] + u[2][l + d[2]] - u[2][l];
    }
    void project() {
        for (int l : cells)
            rhs[l] = divergence(l);
        int a = d[1], b = d[2];
        float omega = 2.f / (1.f + sin(3.14159265 / (1.08 * nz)));
        for (int m = 0; m < 400; m++) {
            for (auto list : {&red, &black})
                for (int l : *list) {
                    float s = p[l - 1] + p[l + 1] + p[l - a] + p[l + a] + p[l - b] + p[l + b];
                    p[l] += omega * ((s - rhs[l]) * inv[l] - p[l]);
                }
            if (m % 8 == 7) {
                float err = 0;
                for (int l : red) {
                    float s = p[l - 1] + p[l + 1] + p[l - a] + p[l + a] + p[l - b] + p[l + b];
                    err = max(err, abs((s - rhs[l]) * inv[l] - p[l]));
                }
                if (err < .00019 * h)
                    break;
            }
        }
        for (int a = 0; a < 3; a++)
            for (int l : faces[a])
                u[a][l] -= p[l] - p[l - d[a]];
        divmax = divrms = 0;
        for (int l : cells) {
            double e = divergence(l) / h;
            divmax = max(divmax, abs(e));
            divrms += e * e;
        }
        divrms = sqrt(divrms / cells.size());
        if (!isfinite(divrms) || divmax > .012)
            throw runtime_error("projection failed");
    }
    void momentum(double dt, double dose) {
        float q = dt / h, mu = dt * .0012 / (h * h);
        for (int a = 0; a < 3; a++) {
            int b = d[a];
            auto &w = u[a];
            for (int l : faces[a]) {
                float s = w[l], val = s;
                for (int j = 0; j < 3; j++) {
                    int e = d[j];
                    float vel =
                        j == a ? s : .25f * (u[j][l] + u[j][l + e] + u[j][l - b] + u[j][l - b + e]);
                    float dm = s - w[l - e], dp = w[l + e] - s;
                    val += mu * (dp - dm) - q * vel * (vel > 0 ? dm : dp);
                }
                if (a == 2)
                    val += dt * (9.81 / 295.15) * .5 * (T[l] + T[l - b]);
                v[a][l] = val;
            }
        }
        for (int a = 0; a < 3; a++)
            for (int l : faces[a])
                u[a][l] = v[a][l];
        if (source >= 0 && dose > 0) {
            for (auto [l, f] : release)
                for (int a = 0; a < 2; a++) {
                    double dir = a ? cos(riders[source].angle) : -sin(riders[source].angle);
                    for (int m : {l, l + d[a]})
                        if (air[m] && air[m - d[a]])
                            u[a][m] += .5 * dir * jet * dose * f / (h * h * h);
                }
        }
        project();
    }
    // Shared face flux, piecewise-linear minmod reconstruction, SSP RK2.
    double flux(const Field &s, double dt, float D) {
        float q = dt / h, r = q * D / h;
        for (int l : cells)
            work[l] = 0;
        for (int a = 0; a < 3; a++) {
            int b = d[a];
            for (int l : cells) {
                float m = (s[l] - s[l - b]) * air[l - b], p = (s[l + b] - s[l]) * air[l + b];
                grad[l] = .5f * (max(0.f, min(m, p)) + min(0.f, max(m, p)));
            }
            for (int l : faces[a]) {
                int i = l - b;
                float w = u[a][l];
                float f = q * w * (w > 0 ? s[i] + grad[i] : s[l] - grad[l]) + r * (s[i] - s[l]);
                work[l] += f;
                work[i] -= f;
            }
        }
        double loss = 0;
        for (auto b : ports) {
            float w = u[b.axis][b.face] * (b.cell == b.face ? -1 : 1);
            if (w > 0) {
                float f = q * w * s[b.cell];
                work[b.cell] -= f;
                loss += f;
            }
        }
        return loss;
    }
    double advance(Field &s, double dt, float D) {
        double loss = flux(s, dt, D);
        for (int l : cells)
            stage[l] = s[l] + work[l];
        loss += flux(stage, dt, D);
        for (int l : cells)
            s[l] = .5f * (s[l] + stage[l] + work[l]);
        return .5 * loss * h * h * h;
    }
    double bound() {
        double peak = 0;
        for (int l : cells) {
            double speed = 0;
            for (int a = 0; a < 3; a++)
                speed += max(0.f, u[a][l + d[a]]) - min(0.f, u[a][l]);
            peak = max(peak, speed);
        }
        return 1.5 * peak / h + 6 * max(.0015, diff) / (h * h);
    }
    void simulate() {
        ofstream log("sensors.csv"), bin("fields.bin", ios::binary), mask("air.bin", ios::binary);
        log << "t,A,B,C,D,E,F,injected_ml,remaining_ml,exhausted_ml,div_max,div_rms,net_m3s,CFL,"
               "peak_K,peak_mps,steps,x2,y2,z2\n"
            << setprecision(10);
        for (int k = 1; k <= nz; k++)
            for (int j = 1; j <= ny; j++)
                for (int i = 1; i <= nx; i++)
                    mask.put(char(air[id(i, j, k)]));
        boundaries(-spin);
        project();
        double t = -spin;
        for (int frame = 0; frame <= lround(end * 5); frame++) {
            double target = frame * .2;
            while (t < target - 1.e-9) {
                double dt = min({maxdt, target - t, .77 / bound()});
                if (t < duration - 1e-9 && t >= 0)
                    dt = min(dt, duration - t);
                if (dt < 1e-8)
                    throw runtime_error("unstable timestep");
                double dose =
                    t < 0 ? 0
                          : vol * 1.e-6 * (min(1., (t + dt) / duration) - min(1., t / duration));
                boundaries(t + .5 * dt);
                momentum(dt, dose);
                double number = dt * bound();
                if (number > .99)
                    throw runtime_error("reduce timestep");
                courant = max(courant, number);
                for (int l : cells)
                    T[l] += dt * heating[l];
                if (dose > 0)
                    for (auto [l, f] : release) {
                        C[l] += dose * f / (h * h * h);
                        T[l] += gasHeat * dose * f / (h * h * h);
                    }
                added += dose;
                advance(T, dt, .0015);
                if (added > 0)
                    escaped += advance(C, dt, diff);
                t += dt;
                steps++;
            }
            t = target;
            log << t;
            for (auto &nose : noses) {
                double value = 0;
                for (auto [l, f] : nose)
                    value += C[l] * f;
                log << "," << value * 1e6;
            }
            double sum = 0, peak = 0, speed = 0, xx = 0, yy = 0, zz = 0;
            for (int l : cells) {
                if (!isfinite(C[l] + T[l]) || C[l] < -1e-11)
                    throw runtime_error("invalid field");
                sum += C[l];
                peak = max(peak, double(T[l]));
                speed = max(speed, sq(u[0][l]) + sq(u[1][l]) + sq(u[2][l]));
                xx += C[l] * sq((l % d[1] - .5 - nx * .5) * h);
                yy += C[l] * sq((l / d[1] % (ny + 2) - .5 - ny * .5) * h);
                zz += C[l] * sq((l / d[2] - .5 - nz * .5) * h);
            }
            double mass = sum * h * h * h;
            if (abs(added - mass - escaped) > 1.e-5 * vol * 1.e-6)
                throw runtime_error("mass balance");
            log << "," << added * 1e6 << "," << mass * 1e6 << "," << escaped * 1e6 << "," << divmax
                << "," << divrms << "," << net << "," << courant << "," << peak << ","
                << sqrt(speed) << "," << steps;
            for (double s : {xx, yy, zz})
                log << "," << s / max(sum, 1.e-30);
            log << endl;
            if (getenv("NO_FIELDS"))
                continue;
            for (auto field : {&C, &T, &u[0], &u[1], &u[2]})
                for (int k = 1; k <= nz; k++)
                    for (int j = 1; j <= ny; j++)
                        bin.write((const char *)&(*field)[id(1, j, k)], nx * sizeof(float));
        }
        if (!log || !bin)
            throw runtime_error("disk write");
    }
};
int main() {
    try {
        Grid g;
        g.simulate();
    } catch (const exception &e) {
        cerr << e.what() << endl;
        return 1;
    }
}
