"""Audit primary PG and EB results from the two intact 22-November packages.

Usage: python recontar_22nov.py PATH_TO_PG_22 PATH_TO_EB_22 OUTDIR
"""
import argparse
import hashlib
from pathlib import Path

import pandas as pd


def check_manifest(directory, name):
    manifest = directory / name
    rows = []
    for line in manifest.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        expected, relative = line.split(maxsplit=1)
        relative = relative.lstrip("*").replace("\\", "/")
        path = directory / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        with path.open("rb") as source:
            actual = hashlib.file_digest(source, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"SHA-256 mismatch: {path}")
        rows.append(relative)
    return dict(package=directory.name, manifest=name, entries=len(rows),
                verified=len(rows), manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest())


def pg_summary(pg):
    archive = pd.read_csv(pg / "margin_runs" / "confirmation_864_pairs.csv")
    assert len(archive) == 864 and not archive.duplicated(["case", "thermal", "condition", "seed"]).any()
    rows = []
    for group, sample in (("todos", archive), ("limite_160F", archive[archive.thermal])):
        iae = sample.IAE < sample.IAE_sqp
        rmse = sample.RMSE < sample.RMSE_sqp
        tv = sample.TV_u <= sample.TV_u_sqp
        rows.append(dict(group=group, pairs=len(sample), iae_win=int(iae.sum()), rmse_win=int(rmse.sum()),
                         joint=int((iae & rmse).sum()), joint_and_tv=int((iae & rmse & tv).sum()),
                         median_iae_ratio=(sample.IAE/sample.IAE_sqp).median(),
                         median_rmse_ratio=(sample.RMSE/sample.RMSE_sqp).median(),
                         median_tv_ratio=(sample.TV_u/sample.TV_u_sqp).median(),
                         samples_exceed_reserve=int((sample.max_T_F>160).sum()),
                         samples_exceed_previous_minimax=int((sample.max_T_F_minimax>160).sum()),
                         samples_exceed_UKF_SQP=int((sample.max_T_F_sqp>160).sum())))
    return pd.DataFrame(rows)


def eb_summary(eb):
    archive = eb / "dupla_termica" / "confirmacao_final"
    candidates = pd.read_csv(archive / "confirmation.csv")
    h16 = candidates[candidates.config == "Banco_projecao_L100_blend16"]
    nmpc = pd.read_csv(archive / "nmpc_dual_confirmation.csv")
    keys = ["plant_law", "case", "seed"]
    data = nmpc.merge(h16, on=keys, suffixes=("_nmpc", "_h16"), validate="one_to_one")
    assert len(data) == 192 and data.status_h16.eq("complete").all() and data.status_nmpc.eq("complete").all()
    rows = []
    for (law, case), both in data.groupby(["plant_law", "case"]):
        iae = both.iae_h16 < both.iae_nmpc
        rmse = both.rmse_xeb_h16 < both.rmse_xeb_nmpc
        row = dict(plant_law=law, scenario=case, pairs=len(both), iae_win=int(iae.sum()),
                   rmse_win=int(rmse.sum()), joint=int((iae & rmse).sum()),
                   joint_and_tv=int((iae & rmse & (both.tv_flow_h16 <= both.tv_flow_nmpc)).sum()),
                   optimizer_fallbacks=int(both.optimizer_fallbacks.sum()),
                   optimizer_nonconverged=int(both.optimizer_nonconverged.sum()))
        for metric in ["iae", "ise", "itae", "rmse_xeb", "rmse_T", "tv_flow"]:
            row[metric+"_h16_vs_nmpc_pct"] = 100*(both[metric+"_h16"].mean()/both[metric+"_nmpc"].mean()-1)
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("pg", "eb", "output"):
        parser.add_argument(arg, type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifests = [check_manifest(args.pg, "SHA256SUMS.txt"),
                 check_manifest(args.eb, "MANIFESTO_SHA256.txt")]
    pd.DataFrame(manifests).to_csv(args.output/"manifestos_22nov.csv", index=False)
    pg_summary(args.pg).to_csv(args.output/"pg22_reserva_recontada.csv", index=False, float_format="%.12g")
    eb_summary(args.eb).to_csv(args.output/"eb22_H16_NMPC40_recontado.csv", index=False, float_format="%.12g")


if __name__=="__main__":
    main()
