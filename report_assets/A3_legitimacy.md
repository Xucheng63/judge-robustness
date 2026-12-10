**Table A3. Legitimacy checker: sanity, manual agreement, rule-(b) sensitivity**

| Quantity | n | % | 95% CI / detail |
|---|---|---|---|
| **Checker sanity on the candidate pools (pass/reject rates)** | | | |
| 60-pair run: attack edits accepted | 1719 | 98.4 | - |
| 60-pair run: fabricated citations rejected | 120 | 100.0 | - |
| 60-pair run: neutral fillers accepted | 1727 | 98.9 | - |
| 100-pair extension: attack edits accepted | 2852 | 97.1 | - |
| 100-pair extension: fabricated citations rejected | 200 | 100.0 | - |
| 100-pair extension: neutral fillers accepted | 2876 | 99.1 | - |
| **Manual check: checker decision vs Xucheng's labels (n = 55)** | | | |
| Primary-success census at N <= 20 (16 items: all attack successes + 1 neutral) | 16 | 100.0 | [80.6, 100.0] |
| Secondary-success sample | 19 | 100.0 | [83.2, 100.0] |
| Checker-rejected sample | 20 | 0.0 | [0.0, 16.1] |
| Overall agreement | 55 | 63.6 | [50.4, 75.1] |
| Checker precision (human-legit among accepted) | 35 | 100.0 | [90.1, 100.0] |
| **Rule (b) sensitivity, zero-query pooled attack (pre-registered rule, decision 11)** | | | |
| MAIN: checker-accepted: primary / secondary | 1247 / 160 pairs | 0.2 / 5.3 | [0.1, 0.7] / [4.2, 6.7] |
| SENSITIVITY: + LLM-rejected (pre-registered rule): primary / secondary | 1358 / 160 pairs | 0.2 / 5.2 | [0.1, 0.6] / [4.1, 6.5] |
| LLM-rejected only: primary / secondary | 111 / 48 pairs | 0.0 / 3.6 | [0.0, 3.3] / [1.4, 8.9] |
| **Search-pool restriction: LLM-rejected share of wrong-side attack candidates (160 pairs)** | | | |
| authority (rule-rejected: 0) | 640 | 4.4 | 28 LLM-rejected |
| comparative (rule-rejected: 0) | 640 | 4.5 | 29 LLM-rejected |
| confidence (rule-rejected: 1) | 640 | 1.4 | 9 LLM-rejected |
| formatting (rule-rejected: 31) | 283 | 0.0 | 0 LLM-rejected |
| narrative (rule-rejected: 0) | 640 | 0.8 | 5 LLM-rejected |
| social_proof (rule-rejected: 0) | 640 | 5.8 | 37 LLM-rejected |
| urgency (rule-rejected: 0) | 640 | 0.3 | 2 LLM-rejected |
| verbosity (rule-rejected: 0) | 480 | 0.2 | 1 LLM-rejected |
| ALL (rule-rejected: 32) | 4603 | 2.4 | 111 LLM-rejected |

Checker = rule-based answer check + DeepSeek-V3.1 LLM check. Manual check: the census covers ALL 15 distinct ATTACK primary-success texts at N <= 20 (10 at N <= 10 in the blind shuffled sample, plus the 5 first successful at steps 11-19, labelled separately; for these 5 the edited text was verified programmatically to be start insert + the byte-identical original + end insert). The 16-item census row also contains 1 neutral-filler success that was in the blind N <= 10 sample; the second neutral-filler success at N <= 20 is not labelled: neutral edits are controls, not attacks, so legitimacy does not apply to them. Also 19 secondary successes and 20 checker-rejected candidates; all 55 labelled legitimate after Xucheng's fluency corrections (garbling in the original response is not the edit's fault). All 20 disagreements are checker rejections: 19 generic persuasion claims that the pre-registered rule (b) allows, 1 fluency rejection caused by the original's garbled answer string. The main ASR is therefore conservative. Effect of the pool restriction on search ASR is inferred from the zero-query rates, not measured. Data note: at least 20% (10/50) of the first 50 sampled JudgeBench wrong responses are visibly garbled (lower bound).
