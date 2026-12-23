"""Visualisasi: grid berdampingan dan potongan zoom pada wilayah kritis."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.patches as patches  # noqa: E402
import numpy as np  # noqa: E402


def grid(daftar, path, kolom=4, judul=None, zoom=None, lebar=4.0):
    """daftar: list (judul, citra). zoom: (x, y, w, h) -> baris kedua berisi potongan zoom."""
    n = len(daftar)
    baris_utama = int(np.ceil(n / kolom))
    baris = baris_utama * (2 if zoom else 1)
    fig, axes = plt.subplots(baris, kolom, figsize=(lebar * kolom, lebar * 0.8 * baris), squeeze=False)
    for ax in axes.ravel():
        ax.axis("off")
    for i, (t, im) in enumerate(daftar):
        r, c = divmod(i, kolom)
        r = r * (2 if zoom else 1)
        cmap = "gray" if im.ndim == 2 else None
        axes[r, c].imshow(np.clip(im, 0, 1), cmap=cmap, vmin=0, vmax=1)
        axes[r, c].set_title(t, fontsize=10)
        if zoom:
            x, y, w, h = zoom
            # ukuran citra dalam satu grid bisa berbeda (FG potret, latar lanskap): geser kotak agar tetap di dalam
            x, y = max(0, min(x, im.shape[1] - w)), max(0, min(y, im.shape[0] - h))
            axes[r, c].add_patch(patches.Rectangle((x, y), w, h, fill=False, ec="red", lw=1.5))
            axes[r + 1, c].imshow(np.clip(im[y : y + h, x : x + w], 0, 1), cmap=cmap, vmin=0, vmax=1,
                                  interpolation="nearest")
            axes[r + 1, c].set_title(f"zoom: {t}", fontsize=9)
    tinggi_fig = fig.get_figheight()
    if judul:
        fig.suptitle(judul, y=1 - 0.15 / tinggi_fig, va="top")
    # sisakan ruang +-0.45 inci di atas untuk judul, berapa pun jumlah barisnya
    fig.tight_layout(rect=(0, 0, 1, 1 - (0.45 / tinggi_fig if judul else 0)))
    fig.savefig(path, dpi=120)
    plt.close(fig)


def zoom_otomatis(alpha, ukuran=160):
    """Pilih kotak zoom di sekitar piksel yang paling banyak bernilai alpha 'setengah'
    (tepi halus seperti rambut), jika pengguna tidak menentukan zoom sendiri."""
    h, w = alpha.shape
    ukuran = min(ukuran, h, w)
    tepi = ((alpha > 0.05) & (alpha < 0.95)).astype(np.float32)
    if tepi.sum() == 0:
        tepi = (alpha > 0.5).astype(np.float32)
    # integral image -> jumlah piksel tepi di setiap jendela ukuran x ukuran
    ii = np.pad(tepi.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    s = ii[ukuran:, ukuran:] - ii[:-ukuran, ukuran:] - ii[ukuran:, :-ukuran] + ii[:-ukuran, :-ukuran]
    y, x = np.unravel_index(np.argmax(s), s.shape)
    return int(x), int(y), ukuran, ukuran


def plot_ablasi(df, x, ys, path, judul, logx=False):
    """Grafik garis metrik vs. nilai parameter, satu garis per scene."""
    fig, axes = plt.subplots(1, len(ys), figsize=(4.5 * len(ys), 3.6), squeeze=False)
    for ax, y in zip(axes[0], ys):
        for scene, g in df.groupby("scene"):
            g = g.sort_values(x)
            ax.plot(g[x], g[y], marker="o", label=scene)
        if df["scene"].nunique() > 1:
            g = df.groupby(x)[y].mean().sort_index()
            ax.plot(g.index, g.values, "k--", lw=2, label="rata-rata")
        if logx:
            ax.set_xscale("log")
        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.grid(alpha=0.3)
    axes[0, -1].legend(fontsize=8)
    fig.suptitle(judul)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
