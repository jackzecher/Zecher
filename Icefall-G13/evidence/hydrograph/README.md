# Hydrograph evidence

Every directory prefixed trial- contains intermediate development states only. None qualifies a final island, a jet or a measured hydrograph. Use each audit.json input hash to identify the exact archive.

* trial-281115-runs-stage2-prior-donor preserves the initial screening failure on runs/281115/stage2.npz. The viewer interpolated incoming-edge discharge toward the full confluence discharge. This early test also used a preliminary graph reduction. It is retained for diagnosis only.
* trial-281115-runs-stage2 applies the corrected donor convention and fixed channel boundaries to the same archived input. Compare the upstream discharge to the viewer discharge at each site. It is inappropriate to attribute all changes in hydrographs to the donor correction because the routing reduction also changed.
* trial-281115-release-stage2 uses the distinct release/281115/stage2.npz snapshot at a simulated age of 1.2 million years before present.
* trial-281115-release-stage3 uses release/281115/stage3.npz at 200,000 years before present to exercise the finite-ice calculation.

All these trial rankings are computed directly from exported river knots. The 40 m screening-window drop is distinct from the free-flight height of a separated jet. No rendered release positions were supplied for these trials. See validation/HYDROGRAPH.md for the equations, limitations and exact replay procedure.
