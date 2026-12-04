"""Render the observed WFST photometry through the reference night."""
from io import BytesIO


def lightcurve_png(curve, night) -> bytes:
    try:
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure
    except ImportError as exc:
        raise ImportError("Light-curve plots require the prompt-lite[plots] extra") from exc

    fig = Figure(figsize=(8, 4), dpi=160, layout="constrained")
    canvas = FigureCanvasAgg(fig)
    ax = fig.subplots()
    for band, color, marker in (("u", "tab:purple", "^"), ("g", "tab:green", "o"), ("r", "tab:red", "s")):
        use = (curve.band == band) & (curve.night_id <= night)
        if use.any():
            ax.errorbar(curve.time_mjd[use], curve.flux_ujy[use], curve.flux_err_ujy[use],
                        fmt=marker, markersize=3, color=color, alpha=.8, capsize=1, label=band)
    if ax.get_legend_handles_labels()[0]:
        ax.legend()
    ax.ticklabel_format(axis="x", useOffset=False)
    ax.set(xlabel="MJD", ylabel="PSF flux (µJy)", title="Observed photometry through reference night")
    with BytesIO() as buffer:
        canvas.print_png(buffer)
        return buffer.getvalue()
