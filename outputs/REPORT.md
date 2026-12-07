# Batch Experiment Report (10 Seeds × 180 Days)

Generated from [ablation.csv](ablation.csv) and [ablation_summary.json](ablation_summary.json) using:

```sh
uv run --locked python -m cheating_simulator.experiments --days 180 --seeds 10 --processes 8 --output-dir outputs
```

All behavioral rules in this simulation are explicit modeling hypotheses, not empirical claims about human behavior.

## Aggregated Results (`N = 10` seeds per condition, `population = 100`, `base_logit = -4.2`)

| `beta_sep` | `beta_peer` | `workplace_friend_bias` | Ever Cheated (Mean ± SD) | Daily Rate (Day 180) | Partnered | `f_known` | Assortativity (Mean ± SD) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| `0.0` | `0.0` | `0.0` | `29.1% ± 7.6%` | `0.006` | `1.000` | `0.116` | `-0.117 ± 0.092` |
| `0.0` | `0.0` | `0.5` | `26.0% ± 5.4%` | `0.002` | `1.000` | `0.095` | `-0.016 ± 0.121` |
| `0.0` | `1.5` | `0.0` | `29.2% ± 4.9%` | `0.004` | `0.994` | `0.112` | `+0.048 ± 0.149` |
| `0.0` | `1.5` | `0.5` | `33.2% ± 5.4%` | `0.008` | `0.988` | `0.138` | `+0.090 ± 0.154` |
| `1.2` | `0.0` | `0.0` | `62.4% ± 5.9%` | `0.008` | `0.988` | `0.340` | `+0.038 ± 0.090` |
| `1.2` | `0.0` | `0.5` | `64.2% ± 8.6%` | `0.004` | `0.996` | `0.330` | `-0.003 ± 0.148` |
| `1.2` | `1.5` | `0.0` | `84.2% ± 7.7%` | `0.068` | `0.936` | `0.613` | `+0.140 ± 0.182` |
| `1.2` | `1.5` | `0.5` | `80.4% ± 8.5%` | `0.057` | `0.964` | `0.556` | `+0.107 ± 0.169` |

```text
Ever-Cheated Mean across Conditions (10 seeds each)
sep=0.0, peer=0.0, bias=0.0 | ██████████████▌                       29.1%
sep=0.0, peer=0.0, bias=0.5 | █████████████                         26.0%
sep=0.0, peer=1.5, bias=0.0 | ██████████████▌                       29.2%
sep=0.0, peer=1.5, bias=0.5 | ████████████████▌                     33.2%
sep=1.2, peer=0.0, bias=0.0 | ███████████████████████████████▏      62.4%
sep=1.2, peer=0.0, bias=0.5 | ████████████████████████████████      64.2%
sep=1.2, peer=1.5, bias=0.0 | ██████████████████████████████████████████ 84.2%
sep=1.2, peer=1.5, bias=0.5 | ████████████████████████████████████████   80.4%
```

## Key Observations
1. **Spatial separation drives baseline prevalence; peer contagion acts as a nonlinear accelerant:** Peer contagion alone (`beta_sep=0.0, beta_peer=1.5`) raises mean ever-cheated prevalence modestly (`29.2%–33.2%` vs. `26.0%–29.1%` null control), whereas spatial separation alone (`beta_sep=1.2, beta_peer=0.0`) more than doubles it (`62.4%–64.2%`). Combining both (`beta_sep=1.2, beta_peer=1.5`) produces `80.4%–84.2%` ever cheated, increases Day-180 daily cheating rate roughly 8–10× (`0.057–0.068` vs. `0.004–0.008`), and lowers active partnered fraction (`0.936–0.964`) via breakup churn.
2. **Social clustering turns positive with peer contagion:** Mean friend-cheating assortativity shifts from near zero/negative (`-0.117` to `+0.038`) under `beta_peer=0.0` to positive (`+0.048` to `+0.140`) under `beta_peer=1.5`.
3. **Structural caveats for future iterations:** Re-paired singles currently retain their separate `home_pos` (gradually increasing non-cohabiting separation over time), and `known_cheaters` has no memory decay, which together sustain high late-run daily rates under combined `(beta_sep=1.2, beta_peer=1.5)`.
