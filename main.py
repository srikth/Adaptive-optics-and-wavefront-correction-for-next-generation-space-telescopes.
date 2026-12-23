import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(5)
N = 96                      # pupil pixels
STEPS = 200
WAVELENGTH_NM = 550

c = (np.arange(N) - N / 2 + 0.5) / (N / 2)
X, Y = np.meshgrid(c, c)
R = np.hypot(X, Y)
PUPIL = (R <= 1) & (R >= 0.2)


def random_surface(rms_nm, power=2.5):
    """Random wavefront map with a power-law spatial spectrum."""
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N)))
    f[0, 0] = np.inf
    noise = rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N))
    s = np.fft.ifft2(noise * f**(-power / 2)).real[PUPIL]
    s -= s.mean()
    return s * rms_nm / s.std()


def influence_matrix(n_act):
    """Gaussian influence function for each actuator of an n x n DM."""
    pos = np.linspace(-1, 1, n_act)
    pitch = pos[1] - pos[0]
    cols = [np.exp(-((X - a)**2 + (Y - b)**2)[PUPIL] / (0.7 * pitch)**2)
            for a in pos for b in pos if np.hypot(a, b) <= 1 + pitch / 2]
    return np.array(cols).T


def run(n_act, gain=0.4, noise_nm=10.0):
    dm = influence_matrix(n_act)
    recon = np.linalg.pinv(dm, rcond=1e-3)    # least-squares reconstructor
    commands = np.zeros(dm.shape[1])
    rms, strehl = [], []
    for k in range(STEPS):
        disturbance = STATIC + DRIFT * np.sin(2 * np.pi * k / 400)
        residual = disturbance - dm @ commands
        residual -= residual.mean()
        phase = 2 * np.pi * residual / WAVELENGTH_NM
        rms.append(residual.std())
        strehl.append(abs(np.exp(1j * phase).mean())**2)
        measured = residual + rng.normal(0, noise_nm, residual.size)
        commands += gain * (recon @ measured)  # applied on the next step
    return np.array(rms), np.array(strehl), residual


STATIC = random_surface(80)
DRIFT = random_surface(30)


def main():
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    print(f"{'DM size':10s}{'Final RMS (nm)':>16s}{'Strehl':>9s}")
    for n_act in (6, 12, 24):
        rms, strehl, _ = run(n_act)
        label = f"{n_act} x {n_act}"
        print(f"{label:10s}{rms[-50:].mean():16.1f}{strehl[-50:].mean():9.3f}")
        ax[0].plot(rms, label=label)
        ax[1].plot(strehl, label=label)
    ax[0].set(xlabel="Loop step", ylabel="Residual RMS (nm)")
    ax[1].set(xlabel="Loop step", ylabel="Strehl ratio at 550 nm")
    ax[0].legend()
    fig.tight_layout()
    fig.savefig("adaptive_optics_results.png", dpi=150)
    plt.show()


if __name__ == "__main__":
    main()
