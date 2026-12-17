# Bias and reasoning cards (R2, R9; rev 3.1)

**Load in R2 (item 7b) and R9.** Short names so a finding can say exactly which problem it means. A card prompts a check; the finding still needs the manuscript quote and a reason. Naming a bias is not evidence that it happened. Fuller treatment: the `scientific-critical-thinking` add-on, if installed.

## Study biases (design and conduct)
| Card | Ask | Typical fix |
|---|---|---|
| Selection bias | Who could enter the sample, and is entry related to exposure and outcome? | Describe recruitment; compare responders with non-responders; restrict the claim |
| Confounding | Is there a common cause of exposure and outcome that is not adjusted for? | Adjust, stratify, state the DAG; sensitivity to unmeasured confounding (E-value) |
| Confounding by indication | Were treatments chosen because of prognosis? | Active comparator, new-user design, or narrow the claim |
| Immortal-time bias | Is follow-up time counted before exposure could start? | Align time zero; landmark or time-varying exposure |
| Collider / selection on outcome | Does conditioning on a common effect create an association? | Remove the conditioning; explain the sampling frame |
| Information / measurement bias | Is the exposure or outcome measured differently between groups? | Blinded assessment; validated instruments; misclassification analysis |
| Recall bias | Do cases remember exposures differently from controls? | Records-based exposure; sensitivity analysis |
| Attrition bias | Is loss to follow-up different between groups or related to outcome? | Flow diagram; missing-data method and sensitivity |
| Performance / detection bias | Did knowledge of allocation change care or assessment? | Blinding, or say why not and its likely direction |
| Regression to the mean | Were units selected for extreme values and then "improved"? | Control group; baseline adjustment |
| Data leakage (ML) | Did any information from the test set reach training or preprocessing? | Split first; group/temporal splits; external validation |
| Pseudo-replication | Are repeated measures treated as independent units? | Mixed models or analysis at the unit of randomisation |
| Publication and reporting bias | Are only favourable outcomes or studies reported? | Registry comparison; funnel or selection models; report all outcomes |
| Spin | Does the abstract or conclusion claim more than the primary result shows? | Lead with the primary outcome; remove unsupported claims |

## Reasoning errors (argument and interpretation)
| Card | Ask |
|---|---|
| Correlation as causation | Is a causal verb used for an associational design? |
| Post hoc ergo propter hoc | Does "after" stand in for "because of"? |
| Ecological fallacy | Are group-level results applied to individuals? |
| Base-rate neglect | Are predictive values or risks given without prevalence? |
| Texas sharpshooter / garden of forking paths | Were hypotheses or subgroups chosen after seeing the data? |
| Absence of evidence as evidence of absence | Is a non-significant result read as "no effect" without an equivalence test or CI? |
| Difference in significance as significant difference | Is a subgroup claim based on one p<0.05 and one p>0.05? |
| Survivorship bias | Are only units that "survived" a process analysed? |
| Overgeneralisation | Do claims reach populations, settings or times the sample does not cover? |
| Circular validation | Is a model validated on the data used to calibrate or select it? |
| Straw man of prior work | Is earlier work described weaker than it is, to enlarge the gap? |
| Appeal to novelty or authority | Is "first" or a famous source carrying an argument the data should carry? |

## Certainty of evidence (reviews and syntheses)
GRADE rates certainty for each outcome as high, moderate, low or very low. Randomised evidence starts high, observational evidence starts low. Downgrade for risk of bias, inconsistency, indirectness, imprecision and publication bias. Upgrade (observational only) for a large effect, a dose-response, or residual confounding that would reduce the effect. A review that gives conclusions without a certainty rating, or rates certainty without saying why, is a finding (Moderate, or Major if the conclusions lean on it). Fields outside health may use another stated scale; the finding is the absence of any stated basis for certainty.
