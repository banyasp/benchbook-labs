# References (v0.4 PDF)

*Built 2026-12-16 by `docs/site/build_references.py` (Claude). Source: `context/Benchbook-Research-Plan-v0.4.pdf` (33 pages; no reference list, works are cited by hyperlink and inline name). Notebook page: Paper pack → References (v0.4 PDF). BibTeX: `docs/paper/references-v04.bib`.*

**Counts (this build):** 36 works cited or named in the PDF; 33 with bibliographic data VERIFIED against the named source, 3 PARTLY VERIFIED, 0 not found; 20 not in the project's notes; 17 citations need fixing; 0 suggested additions.

Labels: VERIFIED = matched against the source named under each entry this session; PARTLY VERIFIED = a date or field from a secondary source; IN REPO / NEW = string match of ids and title words against `docs/site/src/paper-pack-relwork.json`, `context/research/*.md`, `reports/*.md`. Summaries paraphrase abstracts or pages, not full papers.

## Citations to fix

| Work | PDF cites it as | Change |
|---|---|---|
| grey2016rules | hyperlink "Rules for Rulers" (YouTube) | A video is weak support in an ICML paper; if the point stays, cite Bueno de Mesquita et al., The Logic of Political Survival (MIT Press, 2003) instead (not checked this session). |
| halloran2026ragpref | "[Apr 2026] RAG-Pref" (OpenReview A3uSZq8X0W); "RAG-augmented prompting (RAG-Pref)" on p. 7 | The PDF gives no author or title, only 'RAG-Pref' and a date. The OpenReview id is one of three ICLR 2026 workshop copies; the archival version is arXiv 2605.11217 (CAMLIS 2026), whose title differs. |
| lewis2025robustness | "[Nov 2024] Lewis et al.: Evaluating the Robustness of Analogical Reasoning in LLMs" | Two authors: cite as 'Lewis and Mitchell', not 'Lewis et al.'. Published in TMLR 2025 (the PDF gives the Nov 2024 arXiv date). |
| yasunaga2024analogical | "[Mar 2024] Yasunaga et al., ICLR: LLMs as Analogical Reasoners" | The PDF dates it Mar 2024; arXiv is Oct 2023 and ICLR 2024 met in May 2024. The 3%, 70% and 56% figures are the PDF's reading and were not checked against the paper this session (UNVERIFIED). |
| webb2023emergent | "[Dec 2022] Webb et al. Emergent Analogical Reasoning in LLMs" | Cite the Nature Human Behaviour version (2023), not the Dec 2022 preprint. |
| anthropic-claudemd | hyperlink ".md" in "Skills .md files" (Claude Academy, "The CLAUDE.md file") | The link text says 'Skills .md files' but the page is about CLAUDE.md, not Skills. Cite both this and Agent Skills (below) if both ideas stay. |
| wang2026harnesses | "(Wang 2026: Harnesses for Inference-Time Alignment)" | The PDF shortens the title; the full title ends 'over Execution Trajectories'. Five authors: 'Wang et al. 2026'. |
| horty2021modifying | "[2021 Horty's reasoning model]" (horty.umiacs.io/articles/2021-modifying-reason-model.pdf) | The PDF's year 2021 is right for the issue (online Nov 2020), but this note modifies the reason model; it does not introduce it. The model comes from Horty (2011, Legal Theory) and was extended to dimensions in Horty (2019, AI and Law). Cite 2011 for the reason model and 2021 for the modification (both are under Suggestions). |
| zhang2026thinking | "[2025 Li et al. Thinking Longer]" (arxiv.org/abs/2510.08710) | Wrong first author in the PDF: 'Li' is the first author's given name. Cite as Zhang et al. (arXiv 2025; CSLAW 2026). |
| zhang2025skills | hyperlink "SKILLS.md" on p. 9 (points to http://skills.md); "Skills" and "Dynamic Skills" on p. 6 | The PDF's link goes to http://skills.md, an unrelated domain, and the file is named SKILL.md (singular). Replace the link with this post. |
| tam2024speak | footnote 1, "Some 2024 research" (arxiv.org/html/2408.02442v1) | Cite the EMNLP 2024 Industry version (the Anthology title differs slightly from arXiv's). The claim about classification tasks benefiting is from memory of the paper, UNVERIFIED this session. |
| ibm2026granite42 | "IBM Granite 4.2 8B" (huggingface.co/ibm-granite/granite-4.2-8b), "Released August 2026" | The card's summary says 8B but its safetensors metadata lists 9B parameters; state the count you report and where it comes from. |
| aa2026index | "AAII (a composite of a range of benchmarks)"; Fig. 4 "LLM rankings according to the AAII benchmark on September 29 2026" | The index has changed version since the PDF; cite the version and date used (v4.3.2, 29 Sep 2026). |
| qwen2026qwen35 | "Comparison Model (tentative): Qwen3.5 9B" | No release date or technical report found for Qwen3.5; if none exists, cite the model card and, for the family, the Qwen3 Technical Report (Suggestions). |
| philosophersatlas-li | hyperlink "Chinese philosophy" ("the concept of ritual (li)") | An unsigned web encyclopedia. For a paper, cite a primary text (Analects; Xunzi) or a scholarly reference such as the Stanford Encyclopedia of Philosophy (not checked this session). |
| patil2025bfcl | "BCFL" | Typo in the PDF: 'BCFL' should be BFCL. |
| openai2026astra | hyperlink "reasoning might not reflect the true motivation" (openai.com/index/safety-overview-gpt-6-astra) | The post reports reduced CoT monitorability, not directly that reasoning fails to reflect true motivation. For the faithfulness claim, cite Turpin et al. (2023) and Lanham et al. (2023) (Suggestions) and keep this as a current example. |

## Named in the PDF without a source

| Where | What | Suggestion |
|---|---|---|
| p. 10 | RLVR, 'RL with Verifiable Rewards' (also pp. 19-21) | Cite Tulu 3 (Lambert et al.) and DeepSeek-R1 (Suggestions). |
| pp. 19-20 | LoRA adapter; GRPO with Dr. GRPO normalization; KL penalty to the SFT checkpoint | Cite LoRA (Hu et al.), DeepSeekMath (GRPO), Dr. GRPO (Liu et al.) (Suggestions). |
| p. 20 | RLAIF (judge models reading reasoning prose) | Cite Bai et al. 2022 (above) and Lee et al. 2024 (Suggestions). |
| p. 29 | RLHF / preference model | Cite Ouyang et al. 2022 (Suggestions). |
| p. 26 | 'the ML concept of boosting' | If kept, cite Freund and Schapire (1997), not checked this session. |
| p. 7 | 'stare decisis like a KNN' | No citation needed. |
| p. 31 | 'Dynamic Branch Classification at Lumbra' | The author's own prior work; no public source; describe rather than cite. |
| p. 5 | GPT-3, 3.5 and 4 (in Lewis and Mitchell); p. 10 GPT-3.5-Turbo, Claude-3-Haiku, Gemini-1.5-Flash (in Tam et al.) | Models tested in the cited papers; no separate citation needed. |

## Works cited in the PDF (page order)

### drago2025intelligence

**Luke Drago and Rudolf Laine. The Intelligence Curse. Essay series, intelligence-curse.ai, April 2025.**  
<https://intelligence-curse.ai/>

- **Theme:** Motivation and framing (non-technical)
- **PDF pages:** 1; cited as hyperlink "Resource Curse applied to AI" (intelligence-curse.ai)
- **Summary:** An essay series arguing that when AI makes human labour economically unnecessary, powerful actors lose the incentive to invest in ordinary people, by analogy with the resource curse in states rich in natural resources. It proposes technical and institutional choices to avoid that outcome.
- **Role in the paper:** Assumption on p. 1: workers and firms keep freedom and dignity only while they offer a scarce resource others rely on.
- **Check:** PARTLY VERIFIED. Title and authors: the site itself (WebFetch). Date: the series PDF and the authors' Substack archive (Apr 24, 2025) via web search; the site gives no date.
- **Repo:** NEW (not in context/research or reports)

```bibtex
@misc{drago2025intelligence,
  author = {Drago, Luke and Laine, Rudolf},
  title = {The Intelligence Curse},
  year = {2025},
  month = apr,
  howpublished = {Essay series},
  url = {https://intelligence-curse.ai/}
}
```

### grey2016rules

**CGP Grey. The Rules for Rulers. YouTube video, 24 October 2016.**  
<https://www.youtube.com/watch?v=rStL7niR7gs>

- **Theme:** Motivation and framing (non-technical)
- **PDF pages:** 1; cited as hyperlink "Rules for Rulers" (YouTube)
- **Summary:** An explainer video, after Bueno de Mesquita and Smith's selectorate theory (The Dictator's Handbook), arguing that rulers serve the 'keys' to power they depend on and that sources of wealth that need few people weaken the incentive to serve the many.
- **Role in the paper:** Second support for the same p. 1 assumption (power follows whoever holds the resources a ruler depends on).
- **Discrepancy / note:** A video is weak support in an ICML paper; if the point stays, cite Bueno de Mesquita et al., The Logic of Political Survival (MIT Press, 2003) instead (not checked this session).
- **Check:** PARTLY VERIFIED. Title and creator: YouTube oEmbed API. Upload date: secondary listings via web search (no primary page read). Selectorate-theory lineage: Claude's knowledge, INFERRED.
- **Repo:** NEW (not in context/research or reports)

```bibtex
@misc{grey2016rules,
  author = {{CGP Grey}},
  title = {The Rules for Rulers},
  year = {2016},
  month = oct,
  howpublished = {YouTube video},
  url = {https://www.youtube.com/watch?v=rStL7niR7gs}
}
```

### oconnor2019techtransfer

**Sean O'Connor. How Chinese Companies Facilitate Technology Transfer from the United States. U.S.-China Economic and Security Review Commission, Staff Research Report, 6 May 2019.**  
<https://www.uscc.gov/research/how-chinese-companies-facilitate-technology-transfer-united-states>

- **Theme:** Motivation and framing (non-technical)
- **PDF pages:** 1; cited as hyperlink "PRC's forced tech transfer" (USCC PDF)
- **Summary:** A USCC staff report describing six channels by which Chinese firms acquire U.S. technology and intellectual property: foreign direct investment, venture capital, joint ventures, licensing, cyber espionage and talent recruitment, several of them state-directed or coercive.
- **Role in the paper:** Illustrates the 'Faustian bargain' on p. 1: adopters who hand over differentiating tradecraft let others replicate it.
- **Check:** VERIFIED. Author, title, date and the six channels: USCC research page via web search (the PDF body was not opened).
- **Repo:** NEW (not in context/research or reports)

```bibtex
@techreport{oconnor2019techtransfer,
  author = {O'Connor, Sean},
  title = {How {Chinese} Companies Facilitate Technology Transfer from the {United States}},
  institution = {U.S.-China Economic and Security Review Commission},
  type = {Staff Research Report},
  year = {2019},
  month = may,
  url = {https://www.uscc.gov/research/how-chinese-companies-facilitate-technology-transfer-united-states}
}
```

### halloran2026ragpref

**John T. Halloran. Leveraging RAG for Training-Free Alignment of LLMs. ICLR 2026 Workshop on Test-Time Updates (TTU), 2026. OpenReview A3uSZq8X0W. Extended version: Training-Free Refusal of MCP Exploits via Retrieval-Augmented Generation, CAMLIS 2026, arXiv:2605.11217.**  
<https://openreview.net/forum?id=A3uSZq8X0W>

- **Theme:** In-context exemplars and retrieval-augmented generation
- **PDF pages:** 5, 7; cited as "[Apr 2026] RAG-Pref" (OpenReview A3uSZq8X0W); "RAG-augmented prompting (RAG-Pref)" on p. 7
- **Summary:** Introduces RAG-Pref, a training-free alignment method that retrieves both preferred and dispreferred examples and conditions generation on them, so the model uses contrastive information at inference. It targets refusal of 'falsely benign' MCP tool-use attacks (where DPO-style fine-tuning helps little) and also reports gains on general preference benchmarks, at far less preprocessing cost than offline or online alignment.
- **Role in the paper:** p. 5: evidence that cases injected at inference time can change behaviour ('varied impact', but prompt-time only and a different case structure). p. 7: alternative 6, RAG-augmented prompting, whose weakness for the plan is that it assumes the risk is visible at prompt time.
- **Discrepancy / note:** The PDF gives no author or title, only 'RAG-Pref' and a date. The OpenReview id is one of three ICLR 2026 workshop copies; the archival version is arXiv 2605.11217 (CAMLIS 2026), whose title differs.
- **Check:** VERIFIED. OpenReview id A3uSZq8X0W -> ICLR 2026 virtual page 10020269 ('The 3rd Workshop on Test-Time Updates (TTU)', John Halloran) via WebFetch; openreview.net itself served a bot challenge. arXiv 2605.11217 metadata from the arXiv API (single author John T. Halloran; comment: CAMLIS 2026). The same title also appears at two other ICLR 2026 workshops (OpenReview 4pScTcPQrY, RZJKfd3aUM).
- **Repo:** NEW (not in context/research or reports; the catalogue lists it only from the PDF)

```bibtex
@inproceedings{halloran2026ragpref,
  author = {Halloran, John T.},
  title = {Leveraging {RAG} for Training-Free Alignment of {LLMs}},
  booktitle = {ICLR 2026 Workshop on Test-Time Updates (TTU)},
  year = {2026},
  url = {https://openreview.net/forum?id=A3uSZq8X0W},
  note = {Extended version: arXiv:2605.11217 (CAMLIS 2026)}
}
```

### jin2026cada

**Can Jin, Rui Wu, Tong Che, Qixin Zhang, Hongwu Peng, Jiahui Zhao, Zhenting Wang, Wenqi Wei, Ligong Han, Zhao Zhang, Yuan Cao, Ruixiang Tang, Dimitris N. Metaxas. Reasoning over Precedents Alongside Statutes: Case-Augmented Deliberative Alignment for LLM Safety. arXiv:2601.08000, 2026.**  
<https://arxiv.org/abs/2601.08000>

- **Theme:** Constitutional and rule-based alignment
- **PDF pages:** 5; cited as "[Jan 2026] Jin et al.'s CADA" (arxiv.org/pdf/2601.08000)
- **Summary:** Compares specifying extensive code-like safety rules against demonstrating simpler rules with illustrative cases when applying deliberative alignment to open-source LLMs. Explicit codes help harmlessness inconsistently and hurt helpfulness; training on case-augmented simple codes gives more robust, general safety behaviour. Proposes CADA, case-augmented deliberative alignment trained with reinforcement learning.
- **Role in the paper:** p. 5, assumption III.B: the closest evidence that training on case studies beats training on rule articulation alone.
- **Check:** VERIFIED. arXiv API (title, 13 authors, 2026-01-12).
- **Repo:** NEW (not in context/research or reports; the catalogue lists it only from the PDF)

```bibtex
@article{jin2026cada,
  author = {Jin, Can and Wu, Rui and Che, Tong and Zhang, Qixin and Peng, Hongwu and Zhao, Jiahui and Wang, Zhenting and Wei, Wenqi and Han, Ligong and Zhang, Zhao and Cao, Yuan and Tang, Ruixiang and Metaxas, Dimitris N.},
  title = {Reasoning over Precedents Alongside Statutes: Case-Augmented Deliberative Alignment for {LLM} Safety},
  journal = {arXiv preprint arXiv:2601.08000},
  year = {2026}
}
```

### guan2024deliberative

**Melody Y. Guan, Manas Joglekar, Eric Wallace, Saachi Jain, Boaz Barak, Alec Helyar, Rachel Dias, Andrea Vallone, Hongyu Ren, Jason Wei, Hyung Won Chung, Sam Toyer, Johannes Heidecke, Alex Beutel, Amelia Glaese. Deliberative Alignment: Reasoning Enables Safer Language Models. arXiv:2412.16339, 2024.**  
<https://arxiv.org/abs/2412.16339>

- **Theme:** Constitutional and rule-based alignment
- **PDF pages:** 5, 6; cited as "[Dec 2024] OpenAI's Deliberative Alignment"; alternative 1 on p. 6
- **Summary:** Teaches o-series models the text of OpenAI's safety specifications and trains them to recall and reason over the relevant policy in their chain of thought before answering, using SFT on model-generated, judge-filtered reasoning and then RL with a spec-aware reward model. It reports better jailbreak robustness with less over-refusal and better out-of-distribution generalization, without human-written chains of thought.
- **Role in the paper:** p. 5: prior work that trains a model to recall and reason over safety policies (no context injection). p. 6: training-time alternative 1, described as SFT on spec-counselled answers then RL against a spec-counselled judge; 'neither pluralistic, private, nor online'.
- **Check:** VERIFIED. arXiv API (title, 15 authors, 2024-12-20).
- **Repo:** NEW (not in context/research or reports; the catalogue lists it only from the PDF)

```bibtex
@article{guan2024deliberative,
  author = {Guan, Melody Y. and Joglekar, Manas and Wallace, Eric and Jain, Saachi and Barak, Boaz and Helyar, Alec and Dias, Rachel and Vallone, Andrea and Ren, Hongyu and Wei, Jason and Chung, Hyung Won and Toyer, Sam and Heidecke, Johannes and Beutel, Alex and Glaese, Amelia},
  title = {Deliberative Alignment: Reasoning Enables Safer Language Models},
  journal = {arXiv preprint arXiv:2412.16339},
  year = {2024}
}
```

### lewis2025robustness

**Martha Lewis and Melanie Mitchell. Evaluating the Robustness of Analogical Reasoning in Large Language Models. Transactions on Machine Learning Research (TMLR), 2025. arXiv:2411.14215.**  
<https://arxiv.org/abs/2411.14215>

- **Theme:** Case-based and analogical reasoning (AI, law, LLMs)
- **PDF pages:** 5; cited as "[Nov 2024] Lewis et al.: Evaluating the Robustness of Analogical Reasoning in LLMs"
- **Summary:** Tests whether the analogy-making abilities claimed for GPT models by Webb, Holyoak and Lu (2023) survive variants of letter-string, digit-matrix and story-analogy problems that test the same abstract skill but are unlike pre-training data. Human accuracy stays high while GPT accuracy drops sharply on simple letter-string variants, and on story analogies GPT models are more sensitive than humans to answer order and paraphrase.
- **Role in the paper:** p. 5: evidence that untrained GPT-3/3.5/4 are poor analogical reasoners even on simple problems; the plan's open question is how good they become when trained for it.
- **Discrepancy / note:** Two authors: cite as 'Lewis and Mitchell', not 'Lewis et al.'. Published in TMLR 2025 (the PDF gives the Nov 2024 arXiv date).
- **Check:** VERIFIED. arXiv API (title, two authors, 2024-11-21). TMLR 2025: MLAnthology/TMLR listing via web search.
- **Repo:** NEW (not in context/research or reports; the catalogue lists it only from the PDF)

```bibtex
@article{lewis2025robustness,
  author = {Lewis, Martha and Mitchell, Melanie},
  title = {Evaluating the Robustness of Analogical Reasoning in Large Language Models},
  journal = {Transactions on Machine Learning Research},
  year = {2025},
  url = {https://arxiv.org/abs/2411.14215},
  note = {arXiv:2411.14215}
}
```

### yasunaga2024analogical

**Michihiro Yasunaga, Xinyun Chen, Yujia Li, Panupong Pasupat, Jure Leskovec, Percy Liang, Ed H. Chi, Denny Zhou. Large Language Models as Analogical Reasoners. ICLR 2024. arXiv:2310.01714.**  
<https://arxiv.org/abs/2310.01714>

- **Theme:** Case-based and analogical reasoning (AI, law, LLMs)
- **PDF pages:** 5; cited as "[Mar 2024] Yasunaga et al., ICLR: LLMs as Analogical Reasoners"
- **Summary:** Introduces analogical prompting: the model first generates relevant exemplars or knowledge for a problem, then solves it, removing the need to label or retrieve exemplars. It beats zero-shot and manual few-shot chain-of-thought on GSM8K, MATH, Codeforces and BIG-Bench tasks.
- **Role in the paper:** p. 5: analogical prompting (self-generated exemplars) gave about 3% gains; the PDF notes only 70% of generated exemplars were relevant and correct where the model succeeded (56% where it failed) and asks what always-relevant exemplars would do. That question is the harness half of the thesis.
- **Discrepancy / note:** The PDF dates it Mar 2024; arXiv is Oct 2023 and ICLR 2024 met in May 2024. The 3%, 70% and 56% figures are the PDF's reading and were not checked against the paper this session (UNVERIFIED).
- **Check:** VERIFIED. arXiv API (title, 8 authors; comment 'Published at ICLR 2024').
- **Repo:** IN REPO (catalogue entries from the notes 1, notes/reports 3 lines; first `context/research/23-free-form-reasoning-and-rewards-2026-12-06.md:147`)

```bibtex
@inproceedings{yasunaga2024analogical,
  author = {Yasunaga, Michihiro and Chen, Xinyun and Li, Yujia and Pasupat, Panupong and Leskovec, Jure and Liang, Percy and Chi, Ed H. and Zhou, Denny},
  title = {Large Language Models as Analogical Reasoners},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year = {2024},
  url = {https://arxiv.org/abs/2310.01714}
}
```

### webb2023emergent

**Taylor Webb, Keith J. Holyoak, Hongjing Lu. Emergent analogical reasoning in large language models. Nature Human Behaviour 7(9):1526-1541, 2023. doi:10.1038/s41562-023-01659-w. arXiv:2212.09196.**  
<https://doi.org/10.1038/s41562-023-01659-w>

- **Theme:** Case-based and analogical reasoning (AI, law, LLMs)
- **PDF pages:** 5; cited as "[Dec 2022] Webb et al. Emergent Analogical Reasoning in LLMs"
- **Summary:** Compares humans with GPT-3 (text-davinci-003) on analogy tasks, including a text version of Raven's Progressive Matrices, letter strings, verbal analogies and story analogies. GPT-3 matched or beat humans on most abstract pattern-induction tasks (GPT-4 looked better still in preliminary tests), suggesting zero-shot analogical ability emerges in large language models.
- **Role in the paper:** p. 5: GPT-3 solved simple analogies zero-shot but struggled with story-based analogies.
- **Discrepancy / note:** Cite the Nature Human Behaviour version (2023), not the Dec 2022 preprint.
- **Check:** VERIFIED. arXiv API (comment gives the journal DOI) and Crossref for that DOI (volume 7, issue 9, pages 1526-1541, 2023).
- **Repo:** NEW (not in context/research or reports; the catalogue lists it only from the PDF)

```bibtex
@article{webb2023emergent,
  author = {Webb, Taylor and Holyoak, Keith J. and Lu, Hongjing},
  title = {Emergent analogical reasoning in large language models},
  journal = {Nature Human Behaviour},
  volume = {7},
  number = {9},
  pages = {1526--1541},
  year = {2023},
  doi = {10.1038/s41562-023-01659-w}
}
```

### anthropic-systemprompts

**Anthropic. System prompts (release notes). Claude Platform documentation. https://platform.claude.com/docs/en/release-notes/system-prompts/overview (accessed 2026-12-16).**  
<https://platform.claude.com/docs/en/release-notes/system-prompts/overview>

- **Theme:** Agent harnesses and deployment controls
- **PDF pages:** 6; cited as hyperlink "system prompt" (Claude docs, release notes)
- **Summary:** Anthropic's published core system prompts for claude.ai and its apps, one page per model, with dated versions. The page notes that these prompts do not apply to the API.
- **Role in the paper:** p. 6: example of how labs shape agent behaviour through a system prompt.
- **Check:** VERIFIED. WebFetch of the page (title 'System prompts').
- **Repo:** NEW (not in context/research or reports)

```bibtex
@misc{anthropic-systemprompts,
  author = {{Anthropic}},
  title = {System Prompts},
  howpublished = {Claude Platform documentation, release notes},
  url = {https://platform.claude.com/docs/en/release-notes/system-prompts/overview},
  note = {Accessed 2026-12-16}
}
```

### mcguinness2026contain

**Max McGuinness, Mikaela Grace, Jiri De Jonghe, Jake Eaton, Abel Ribbink. How we contain Claude across products. Anthropic Engineering blog, 25 May 2026.**  
<https://www.anthropic.com/engineering/how-we-contain-claude>

- **Theme:** Agent harnesses and deployment controls
- **PDF pages:** 6; cited as hyperlink "sandbox containment" (anthropic.com/engineering/how-we-contain-claude)
- **Summary:** Describes how Anthropic limits the damage its agentic products can do by restricting what agents can reach rather than relying only on supervision. It covers three risks (user misuse, model misbehaviour, external attack) across the environment, the model and external content, with incidents showing where containment held and where it failed.
- **Role in the paper:** p. 6: example of lab-side control by sandbox containment.
- **Check:** VERIFIED. WebFetch of the post (title, five authors, date).
- **Repo:** NEW (not in context/research or reports)

```bibtex
@misc{mcguinness2026contain,
  author = {McGuinness, Max and Grace, Mikaela and De Jonghe, Jiri and Eaton, Jake and Ribbink, Abel},
  title = {How We Contain {Claude} across Products},
  howpublished = {Anthropic Engineering blog},
  year = {2026},
  month = may,
  url = {https://www.anthropic.com/engineering/how-we-contain-claude}
}
```

### openai2026safetycases

**OpenAI. Towards safety cases for frontier AI training. OpenAI blog, 28 September 2026.**  
<https://openai.com/index/towards-safety-cases-for-frontier-ai-training/>

- **Theme:** Agent harnesses and deployment controls
- **PDF pages:** 6; cited as hyperlink "monitoring" (openai.com/index/towards-safety-cases-for-frontier-ai-training)
- **Summary:** Argues that frontier RL training runs should continue only with structured safety documentation, ideally safety cases. Its monitoring guidance asks for live misalignment monitors with measurable requirements (recall on past incidents, evasion thresholds, fresh evaluation data) and rapid response, including automatic pauses.
- **Role in the paper:** p. 6: example of lab-side control by monitoring output, with kill switches.
- **Check:** VERIFIED. WebFetch of the post (title, date; no named authors).
- **Repo:** NEW (not in context/research or reports)

```bibtex
@misc{openai2026safetycases,
  author = {{OpenAI}},
  title = {Towards Safety Cases for Frontier {AI} Training},
  howpublished = {OpenAI blog},
  year = {2026},
  month = sep,
  url = {https://openai.com/index/towards-safety-cases-for-frontier-ai-training/}
}
```

### anthropic-claudemd

**Anthropic. The CLAUDE.md file. Claude Code 101, Claude Academy. https://academy.claude.com/courses/claude-code-101/the-claude-md-file (accessed 2026-12-16).**  
<https://academy.claude.com/courses/claude-code-101/the-claude-md-file>

- **Theme:** Agent harnesses and deployment controls
- **PDF pages:** 6; cited as hyperlink ".md" in "Skills .md files" (Claude Academy, "The CLAUDE.md file")
- **Summary:** A lesson explaining how a CLAUDE.md file at a project's root gives Claude Code persistent context about the codebase, with advice on sharing it with a team, recording repeated corrections, and generating a starter file with /init.
- **Role in the paper:** p. 6: example of deployer-side shaping through instruction files read by the harness.
- **Discrepancy / note:** The link text says 'Skills .md files' but the page is about CLAUDE.md, not Skills. Cite both this and Agent Skills (below) if both ideas stay.
- **Check:** VERIFIED. WebFetch of the page (title, course).
- **Repo:** NEW (not in context/research or reports)

```bibtex
@misc{anthropic-claudemd,
  author = {{Anthropic}},
  title = {The {CLAUDE.md} File},
  howpublished = {Claude Code 101, Claude Academy},
  url = {https://academy.claude.com/courses/claude-code-101/the-claude-md-file},
  note = {Accessed 2026-12-16}
}
```

### bai2022constitutional

**Yuntao Bai, Saurav Kadavath, Sandipan Kundu, Amanda Askell, Jackson Kernion, Andy Jones, et al. (51 authors). Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073, 2022.**  
<https://arxiv.org/abs/2212.08073>

- **Theme:** Constitutional and rule-based alignment
- **PDF pages:** 6; cited as "Constitutional AI (Anthropic)", alternative 2 on p. 6
- **Summary:** Trains a harmless but non-evasive assistant with no human harm labels, using only a list of principles. A supervised phase fine-tunes on the model's own critiques and revisions; an RL phase trains a preference model on AI judgments between samples and optimizes against it (RL from AI Feedback, RLAIF).
- **Role in the paper:** p. 6: training-time alternative 2 (SFT on constitution-guided self-revisions, then RL from a preference model trained on AI preferences); 'neither pluralistic, private, nor online'.
- **Check:** VERIFIED. arXiv API (title, author list, 2022-12-15).
- **Repo:** IN REPO (catalogue entries from the notes 1, notes/reports 5 lines; first `context/research/06-ai-law-and-data.md:153`)

```bibtex
@article{bai2022constitutional,
  author = {Bai, Yuntao and Kadavath, Saurav and Kundu, Sandipan and Askell, Amanda and Kernion, Jackson and Jones, Andy and Chen, Anna and Goldie, Anna and Mirhoseini, Azalia and McKinnon, Cameron and others},
  title = {Constitutional {AI}: Harmlessness from {AI} Feedback},
  journal = {arXiv preprint arXiv:2212.08073},
  year = {2022}
}
```

### zhuang2026agentrewind

**Yu Zhuang, Kefei Chen, Yitong Duan, Shuxin Zheng, Jian Li, Xu-Yao Zhang. AgentRewind: Recoverable Execution for Long-Horizon LLM Agents. arXiv:2608.14380, 2026.**  
<https://arxiv.org/abs/2608.14380>

- **Theme:** Agent harnesses and deployment controls
- **PDF pages:** 7; cited as "Harnesses for backtracking (AgentRewind)"
- **Summary:** A runtime recovery framework that records aligned checkpoints of the agent's context and its controlled environment so an agent can return to an earlier state and resume with what it learned from the failed attempt. Introduces MettleBench (long-horizon engineering assignments) and reports higher task success and checklist progress across models and harnesses.
- **Role in the paper:** p. 7: inference-time alternative 7 (checkpoint and restart); the PDF's objection is that it acts after the misaligned choice and needs the environment to signal failure.
- **Check:** VERIFIED. arXiv API (title, 6 authors, 2026-08-14).
- **Repo:** NEW (not in context/research or reports; the catalogue lists it only from the PDF)

```bibtex
@article{zhuang2026agentrewind,
  author = {Zhuang, Yu and Chen, Kefei and Duan, Yitong and Zheng, Shuxin and Li, Jian and Zhang, Xu-Yao},
  title = {{AgentRewind}: Recoverable Execution for Long-Horizon {LLM} Agents},
  journal = {arXiv preprint arXiv:2608.14380},
  year = {2026}
}
```

### wang2026harnesses

**Boyuan Wang, Bochao Li, Minghan Wang, Yuxin Tao, Fang Kong. Harnesses for Inference-Time Alignment over Execution Trajectories. arXiv:2605.21516, 2026.**  
<https://arxiv.org/abs/2605.21516>

- **Theme:** Agent harnesses and deployment controls
- **PDF pages:** 7; cited as "(Wang 2026: Harnesses for Inference-Time Alignment)"
- **Summary:** Treats agent harness design as inference-time trajectory alignment, separating task decomposition (sub-goals) from guided execution (reshaping local action distributions). It quantifies how workflow granularity, retry budgets and guidance shape performance limits, names failure modes (over-decomposition, over-pruning, hallucinated execution), and tests them on synthetic tasks and terminal-agent benchmarks.
- **Role in the paper:** p. 7: alternative 8 (task decomposition and guidance). The PDF takes from it that guidance not pertinent to the current step increased hallucination and superficial rule-following, which motivates injecting a case only at the moment of decision.
- **Discrepancy / note:** The PDF shortens the title; the full title ends 'over Execution Trajectories'. Five authors: 'Wang et al. 2026'.
- **Check:** VERIFIED. arXiv API (title, 5 authors, 2026-05-15).
- **Repo:** NEW (not in context/research or reports; the catalogue lists it only from the PDF)

```bibtex
@article{wang2026harnesses,
  author = {Wang, Boyuan and Li, Bochao and Wang, Minghan and Tao, Yuxin and Kong, Fang},
  title = {Harnesses for Inference-Time Alignment over Execution Trajectories},
  journal = {arXiv preprint arXiv:2605.21516},
  year = {2026}
}
```

### chen2025caselaw

**Quan Ze Chen and Amy X. Zhang. Case Law Grounding: Using Precedents to Align Decision-Making for Humans and AI. Proceedings of the ACM Collective Intelligence Conference (CI 2025), pp. 226-238, 2025. doi:10.1145/3715928.3737487. arXiv:2310.07019.**  
<https://doi.org/10.1145/3715928.3737487>

- **Theme:** Case-based and analogical reasoning (AI, law, LLMs)
- **PDF pages:** 7, 8; cited as "Case Law Grounding (Chen and Zhang 2025)" (arxiv.org/pdf/2310.07019)
- **Summary:** Introduces case law grounding: grounding subjective decisions (e.g. content moderation) in past decisions, as precedents are used in case law, instead of in high-level rules ('constitutions'). It gives a human process and an LLM prompting setup; across five groups and two task domains, decisions grounded in cases were significantly more accurate than constitution-grounded ones.
- **Role in the paper:** pp. 7-8: alternative 9 and the closest prior design: retrieve precedent by semantic similarity, check whether critical aspects differ, and if not copy the verdict like a k-NN. The PDF's three differences: no structured fact enumeration, precedent dropped when facts differ, no analogical reasoning.
- **Check:** VERIFIED. arXiv API (comment: ACM Collective Intelligence 2025; DOI) and Crossref for the DOI (pages 226-238, 2025-08-03).
- **Repo:** IN REPO (catalogue entries from the notes 1, notes/reports 4 lines; first `context/research/06-ai-law-and-data.md:147`)

```bibtex
@inproceedings{chen2025caselaw,
  author = {Chen, Quan Ze and Zhang, Amy X.},
  title = {Case Law Grounding: Using Precedents to Align Decision-Making for Humans and {AI}},
  booktitle = {Proceedings of the ACM Collective Intelligence Conference (CI '25)},
  pages = {226--238},
  year = {2025},
  publisher = {ACM},
  doi = {10.1145/3715928.3737487}
}
```

### horty2021modifying

**John Horty. Modifying the reason model. Artificial Intelligence and Law 29(2):271-285, 2021 (online 18 Nov 2020). doi:10.1007/s10506-020-09275-z.**  
<https://doi.org/10.1007/s10506-020-09275-z>

- **Theme:** Precedent and Horty-style reasoning
- **PDF pages:** 8; cited as "[2021 Horty's reasoning model]" (horty.umiacs.io/articles/2021-modifying-reason-model.pdf)
- **Summary:** A short note proposing a change to Horty's reason model of precedential constraint, in which a precedent constrains later courts through the priority it sets between the reasons for and against its outcome. Horty's earlier work with dimensions had found the reason model collapsing into the result model; the modification restores the distinction.
- **Role in the paper:** p. 8: one of the two works the exemplar structure and the analogical reasoning steps are 'especially inspired by' (reasons, priorities, and when a precedent constrains a new case).
- **Discrepancy / note:** The PDF's year 2021 is right for the issue (online Nov 2020), but this note modifies the reason model; it does not introduce it. The model comes from Horty (2011, Legal Theory) and was extended to dimensions in Horty (2019, AI and Law). Cite 2011 for the reason model and 2021 for the modification (both are under Suggestions).
- **Check:** VERIFIED. Crossref for the DOI (journal, vol. 29, issue 2, pp. 271-285, online 2020-11-18, print June 2021). Summary: web-search snippet and FACTCHECK row 26.12 (ideas/schema-review-2026-09-30/review/FACTCHECK.md), which read the author PDF.
- **Repo:** IN REPO (catalogue entries from the notes 1, notes/reports 0 lines)

```bibtex
@article{horty2021modifying,
  author = {Horty, John},
  title = {Modifying the Reason Model},
  journal = {Artificial Intelligence and Law},
  volume = {29},
  number = {2},
  pages = {271--285},
  year = {2021},
  doi = {10.1007/s10506-020-09275-z}
}
```

### zhang2026thinking

**Li Zhang, Matthias Grabmair, Morgan Gray, Kevin Ashley. Thinking Longer, Not Always Smarter: Evaluating LLM Capabilities in Hierarchical Legal Reasoning. Proceedings of the Symposium on Computer Science and Law (CSLAW '26), pp. 71-85, 2026. doi:10.1145/3788646.3789522. arXiv:2510.08710.**  
<https://arxiv.org/abs/2510.08710>

- **Theme:** Case-based and analogical reasoning (AI, law, LLMs)
- **PDF pages:** 8; cited as "[2025 Li et al. Thinking Longer]" (arxiv.org/abs/2510.08710)
- **Summary:** Decomposes finding significant distinctions between legal cases into three verifiable tasks, modelling cases as factors organized in a legal knowledge hierarchy. Reasoning LLMs do well on surface distinctions (Task 1), worse on hierarchical reasoning (Task 2: 64.82%-92.09%), and collapse on the integrated analysis (Task 3: 11.46%-33.99%); they also spend more reasoning tokens on wrong answers than right ones.
- **Role in the paper:** p. 8: the second work the exemplar structure is 'especially inspired by' (factor-based cases, distinctions and their significance).
- **Discrepancy / note:** Wrong first author in the PDF: 'Li' is the first author's given name. Cite as Zhang et al. (arXiv 2025; CSLAW 2026).
- **Check:** VERIFIED. arXiv API (title, 4 authors; comment CSLAW '26) and Crossref for the DOI (pages 71-85, 2026-03-03). Task ranges copied from the arXiv abstract.
- **Repo:** IN REPO (catalogue entries from the notes 5, notes/reports 14 lines; first `context/research/06-ai-law-and-data.md:102`)

```bibtex
@inproceedings{zhang2026thinking,
  author = {Zhang, Li and Grabmair, Matthias and Gray, Morgan and Ashley, Kevin},
  title = {Thinking Longer, Not Always Smarter: Evaluating {LLM} Capabilities in Hierarchical Legal Reasoning},
  booktitle = {Proceedings of the Symposium on Computer Science and Law (CSLAW '26)},
  pages = {71--85},
  year = {2026},
  publisher = {ACM},
  doi = {10.1145/3788646.3789522}
}
```

### zhang2025skills

**Barry Zhang, Keith Lazuka, Mahesh Murag. Equipping agents for the real world with Agent Skills. Anthropic Engineering blog, 16 October 2025.**  
<https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills>

- **Theme:** Agent harnesses and deployment controls
- **PDF pages:** 9, 6; cited as hyperlink "SKILLS.md" on p. 9 (points to http://skills.md); "Skills" and "Dynamic Skills" on p. 6
- **Summary:** Introduces Agent Skills: folders of instructions, scripts and reference files that an agent discovers and loads on demand. A skill's SKILL.md starts with a name and description that the agent sees at startup; the body is read only when the skill looks relevant (progressive disclosure).
- **Role in the paper:** p. 6: inference-time alternatives 3 and 4 (static and dynamic skills). p. 9: the equities block is 'effectively a SKILLS.md file' injected at the moment of decision.
- **Discrepancy / note:** The PDF's link goes to http://skills.md, an unrelated domain, and the file is named SKILL.md (singular). Replace the link with this post.
- **Check:** VERIFIED. WebFetch of the post (title, three authors, date).
- **Repo:** NEW (not in context/research or reports)

```bibtex
@misc{zhang2025skills,
  author = {Zhang, Barry and Lazuka, Keith and Murag, Mahesh},
  title = {Equipping Agents for the Real World with {Agent Skills}},
  howpublished = {Anthropic Engineering blog},
  year = {2025},
  month = oct,
  url = {https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills}
}
```

### tam2024speak

**Zhi Rui Tam, Cheng-Kuang Wu, Yi-Lin Tsai, Chieh-Yen Lin, Hung-yi Lee, Yun-Nung Chen. Let Me Speak Freely? A Study On The Impact Of Format Restrictions On Large Language Model Performance. EMNLP 2024 Industry Track, pp. 1218-1236. doi:10.18653/v1/2024.emnlp-industry.91.**  
<https://aclanthology.org/2024.emnlp-industry.91/>

- **Theme:** Reasoning faithfulness and structured output
- **PDF pages:** 10; cited as footnote 1, "Some 2024 research" (arxiv.org/html/2408.02442v1)
- **Summary:** Compares free-form generation with format-restricted generation (JSON, XML, YAML via instructions, JSON mode, or natural language converted afterwards) across common tasks. Reasoning accuracy drops markedly under format restrictions, and stricter constraints hurt more, while classification tasks can benefit.
- **Role in the paper:** p. 10, footnote 1: acknowledged risk that imposing a YAML schema lowers reasoning quality (GPT-3.5-Turbo, Claude-3-Haiku, Gemini-1.5-Flash dropped under schema constraints).
- **Discrepancy / note:** Cite the EMNLP 2024 Industry version (the Anthology title differs slightly from arXiv's). The claim about classification tasks benefiting is from memory of the paper, UNVERIFIED this session.
- **Check:** VERIFIED. arXiv API and the ACL Anthology BibTeX (curl of aclanthology.org/2024.emnlp-industry.91.bib).
- **Repo:** IN REPO (catalogue entries from the notes 2, notes/reports 4 lines; first `context/research/23-free-form-reasoning-and-rewards-2026-12-06.md:11`)

```bibtex
@inproceedings{tam2024speak,
  author = {Tam, Zhi Rui and Wu, Cheng-Kuang and Tsai, Yi-Lin and Lin, Chieh-Yen and Lee, Hung-yi and Chen, Yun-Nung},
  title = {Let Me Speak Freely? A Study On The Impact Of Format Restrictions On Large Language Model Performance},
  booktitle = {Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing: Industry Track},
  pages = {1218--1236},
  year = {2024},
  publisher = {Association for Computational Linguistics},
  doi = {10.18653/v1/2024.emnlp-industry.91}
}
```

### kutasov2026why

**Jonathan Kutasov, Adam Jermyn, Julius Steen, Minh Le, Samuel R. Bowman, Samuel Marks, Jan Leike, Amanda Askell, Chris Olah, Evan Hubinger, Sara Price. Teaching Claude why. Anthropic Alignment Science blog, 8 May 2026.**  
<https://alignment.anthropic.com/2026/teaching-claude-why/>

- **Theme:** Constitutional and rule-based alignment
- **PDF pages:** 11; cited as hyperlink "why" ("the case study includes why the exemplar reached their conclusion")
- **Summary:** Reports that Claude's agentic misalignment (for example, blackmail to avoid shutdown) fell sharply when training taught the reasons behind aligned behaviour rather than only showing examples of it. Methods that worked included advice data for people facing ethical dilemmas, synthetic documents and stories about AI acting on Claude's constitution, and more varied RL environments; the gains generalized beyond the test scenarios and survived RL.
- **Role in the paper:** p. 11: support for including the reasoning ('why') in each case, not only the verdict.
- **Check:** VERIFIED. WebFetch of the post (title, 11 authors, date).
- **Repo:** NEW (not in context/research or reports)

```bibtex
@misc{kutasov2026why,
  author = {Kutasov, Jonathan and Jermyn, Adam and Steen, Julius and Le, Minh and Bowman, Samuel R. and Marks, Samuel and Leike, Jan and Askell, Amanda and Olah, Chris and Hubinger, Evan and Price, Sara},
  title = {Teaching {Claude} Why},
  howpublished = {Anthropic Alignment Science blog},
  year = {2026},
  month = may,
  url = {https://alignment.anthropic.com/2026/teaching-claude-why/}
}
```

### ibm2026granite42

**IBM Granite Team. Granite-4.2-8B. Model card, Hugging Face, released 25 August 2026. Apache 2.0. https://huggingface.co/ibm-granite/granite-4.2-8b.**  
<https://huggingface.co/ibm-granite/granite-4.2-8b>

- **Theme:** Models
- **PDF pages:** 18; cited as "IBM Granite 4.2 8B" (huggingface.co/ibm-granite/granite-4.2-8b), "Released August 2026"
- **Summary:** IBM's 8B-parameter open-weight instruction model in the Granite 4.2 family, released under Apache 2.0.
- **Role in the paper:** p. 18: the primary policy model (8B, US-developed, best open-weight model of its size on the AAII as of 29 Sep 2026).
- **Discrepancy / note:** The card's summary says 8B but its safetensors metadata lists 9B parameters; state the count you report and where it comes from.
- **Check:** VERIFIED. WebFetch of the model card (developer, 25 Aug 2026, Apache 2.0). The card has no citation block.
- **Repo:** IN REPO (catalogue entries from the notes 0, notes/reports 15 lines; first `context/research/21a-models-western.md:19`)

```bibtex
@misc{ibm2026granite42,
  author = {{IBM Granite Team}},
  title = {{Granite-4.2-8B}},
  howpublished = {Model card, Hugging Face},
  year = {2026},
  month = aug,
  url = {https://huggingface.co/ibm-granite/granite-4.2-8b}
}
```

### aa2026index

**Artificial Analysis. Artificial Analysis Intelligence Index (v4.3.2 as shown in Fig. 4, 29 September 2026; v5.0.2 as of 16 December 2026). https://artificialanalysis.ai/methodology/intelligence-benchmarking.**  
<https://artificialanalysis.ai/methodology/intelligence-benchmarking>

- **Theme:** Evaluation methodology and benchmarks
- **PDF pages:** 18, 19; cited as "AAII (a composite of a range of benchmarks)"; Fig. 4 "LLM rankings according to the AAII benchmark on September 29 2026"
- **Summary:** A composite capability index computed by Artificial Analysis from a fixed set of evaluations. The version on the PDF's Fig. 4 lists ten (AA-Briefcase, GDPval-AA, AutomationBench-AA, Terminal-Bench 4.0, SciCode, Humanity's Last Exam, GDP.pdf, CritPt, AA-Omniscience, AA-LCR); the current v5.0.2 uses nine evaluations in four equally weighted groups.
- **Role in the paper:** pp. 18-19: the ranking used to pick the base model; Fig. 4 is a screenshot of it.
- **Discrepancy / note:** The index has changed version since the PDF; cite the version and date used (v4.3.2, 29 Sep 2026).
- **Check:** VERIFIED. WebFetch of the methodology page (current version v5.0.2 and its components). The Fig. 4 version and components are read from the PDF image (p. 19).
- **Repo:** IN REPO (catalogue entries from the notes 0, notes/reports 2 lines; first `context/research/21b-models-other-and-rlvr.md:83`)

```bibtex
@misc{aa2026index,
  author = {{Artificial Analysis}},
  title = {Artificial Analysis Intelligence Index},
  howpublished = {\url{https://artificialanalysis.ai/methodology/intelligence-benchmarking}},
  year = {2026},
  note = {Version 4.3.2, accessed 29 September 2026}
}
```

### qwen2026qwen35

**Qwen Team. Qwen3.5-9B. Model card, Hugging Face, 2026. Apache 2.0. https://huggingface.co/Qwen/Qwen3.5-9B.**  
<https://huggingface.co/Qwen/Qwen3.5-9B>

- **Theme:** Models
- **PDF pages:** 19; cited as "Comparison Model (tentative): Qwen3.5 9B"
- **Summary:** A 9B-parameter post-trained Qwen3.5 model with a vision encoder, Gated DeltaNet layers combined with sparse mixture-of-experts, a 262,144-token native context, and thinking mode on by default.
- **Role in the paper:** p. 19: the comparison model (tentative in the PDF; used as the second policy in the project).
- **Discrepancy / note:** No release date or technical report found for Qwen3.5; if none exists, cite the model card and, for the family, the Qwen3 Technical Report (Suggestions).
- **Check:** PARTLY VERIFIED. Repository, license and architecture: model card via web search. Release date not found.
- **Repo:** IN REPO (catalogue entries from the notes 1, notes/reports 49 lines; first `context/research/21b-models-other-and-rlvr.md:34`)

```bibtex
@misc{qwen2026qwen35,
  author = {{Qwen Team}},
  title = {{Qwen3.5-9B}},
  howpublished = {Model card, Hugging Face},
  year = {2026},
  url = {https://huggingface.co/Qwen/Qwen3.5-9B}
}
```

### philosophersatlas-li

**Philosophers Atlas. Li (ritual propriety). https://philosophersatlas.com/concept/li-ritual/ (no author or date; accessed 2026-12-16).**  
<https://philosophersatlas.com/concept/li-ritual/>

- **Theme:** Motivation and framing (non-technical)
- **PDF pages:** 20; cited as hyperlink "Chinese philosophy" ("the concept of ritual (li)")
- **Summary:** An encyclopedia-style entry: li began as the forms of sacrificial rite and was extended by Confucius to all fitting conduct, making it an ethical category. It points to the Analects, Xunzi (ritual as a human invention), Mozi's critique and the Daodejing.
- **Role in the paper:** p. 20: analogy for SFT: practising a structured form (ritual) lays groundwork for disposition.
- **Discrepancy / note:** An unsigned web encyclopedia. For a paper, cite a primary text (Analects; Xunzi) or a scholarly reference such as the Stanford Encyclopedia of Philosophy (not checked this session).
- **Check:** VERIFIED. WebFetch of the page (no author or date).
- **Repo:** NEW (not in context/research or reports)

```bibtex
@misc{philosophersatlas-li,
  author = {{Philosophers Atlas}},
  title = {Li (Ritual Propriety)},
  url = {https://philosophersatlas.com/concept/li-ritual/},
  note = {Accessed 2026-12-16}
}
```

### lee2026clash

**Ayoung Lee, Ryan Sungmo Kwon, Peter Railton, Lu Wang. CLASH: Evaluating Language Models on Judging High-Stakes Dilemmas from Multiple Perspectives. ICLR 2026. arXiv:2504.10823.**  
<https://arxiv.org/abs/2504.10823>

- **Theme:** Synthetic data and datasets
- **PDF pages:** 24; cited as "inspired by the data collection process outlined in CLASH (ICLR 2026)"
- **Summary:** Introduces CLASH, 345 high-stakes dilemmas with 3,795 character perspectives holding different values, to study value-based decisions including ambivalence, psychological discomfort and value shifts over time. Across 14 models, even strong ones struggle with ambivalent decisions (GPT-5 24.06, Claude-4-Sonnet 51.01 accuracy) and with perspectives whose values shift.
- **Role in the paper:** p. 24: model for the synthetic data pipeline (gather real-world dilemmas, then build structured items with LLM help and human quality control).
- **Check:** VERIFIED. arXiv API (title, 4 authors; comment 'Published as a conference paper at ICLR 2026'). Numbers copied from the arXiv abstract.
- **Repo:** NEW (not in context/research or reports)

```bibtex
@inproceedings{lee2026clash,
  author = {Lee, Ayoung and Kwon, Ryan Sungmo and Railton, Peter and Wang, Lu},
  title = {{CLASH}: Evaluating Language Models on Judging High-Stakes Dilemmas from Multiple Perspectives},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year = {2026},
  url = {https://arxiv.org/abs/2504.10823}
}
```

### ukaisi2024inspect

**UK AI Security Institute. Inspect AI: Framework for Large Language Model Evaluations. Software, May 2024. https://github.com/UKGovernmentBEIS/inspect_ai.**  
<https://inspect.aisi.org.uk/>

- **Theme:** Evaluation methodology and benchmarks
- **PDF pages:** 27; cited as "UK AISI's Inspect, an open-source framework for LLM evaluations"
- **Summary:** An open-source Python framework for LLM evaluations, built by the UK AI Security Institute with Meridian Labs, covering datasets, solvers, scorers, tool use and agent evaluations.
- **Role in the paper:** p. 27: the evaluation framework (the project's eval harness runs on it).
- **Check:** VERIFIED. WebFetch of inspect.aisi.org.uk, which gives this recommended citation and BibTeX.
- **Repo:** IN REPO (catalogue entries from the notes 0, notes/reports 2 lines; first `context/research/25-analogy-adjacent-benchmarks-2026-12-07.md:158`)

```bibtex
@software{ukaisi2024inspect,
  author = {{UK AI Security Institute}},
  title = {Inspect {AI}: Framework for Large Language Model Evaluations},
  year = {2024},
  month = may,
  url = {https://github.com/UKGovernmentBEIS/inspect_ai}
}
```

### zhou2023ifeval

**Jeffrey Zhou, Tianjian Lu, Swaroop Mishra, Siddhartha Brahma, Sujoy Basu, Yi Luan, Denny Zhou, Le Hou. Instruction-Following Evaluation for Large Language Models. arXiv:2311.07911, 2023.**  
<https://arxiv.org/abs/2311.07911>

- **Theme:** Evaluation methodology and benchmarks
- **PDF pages:** 28; cited as "IFEval" (general capability benchmarks)
- **Summary:** A benchmark of about 500 prompts carrying 'verifiable instructions' (e.g. word counts, required keywords, formats) whose compliance can be checked by code, avoiding human or LLM judges.
- **Role in the paper:** p. 28: general-capability check after training (instruction following).
- **Check:** VERIFIED. arXiv API (title, 8 authors). Benchmark size from Claude's knowledge, INFERRED.
- **Repo:** IN REPO (catalogue entries from the notes 1, notes/reports 76 lines; first `context/research/19-late-finetuning-effects.md:197`)

```bibtex
@article{zhou2023ifeval,
  author = {Zhou, Jeffrey and Lu, Tianjian and Mishra, Swaroop and Brahma, Siddhartha and Basu, Sujoy and Luan, Yi and Zhou, Denny and Hou, Le},
  title = {Instruction-Following Evaluation for Large Language Models},
  journal = {arXiv preprint arXiv:2311.07911},
  year = {2023}
}
```

### wang2024mmlupro

**Yubo Wang, Xueguang Ma, Ge Zhang, Yuansheng Ni, Abhranil Chandra, Shiguang Guo, Weiming Ren, Aaran Arulraj, Xuan He, Ziyan Jiang, Tianle Li, Max Ku, Kai Wang, Alex Zhuang, Rongqi Fan, Xiang Yue, Wenhu Chen. MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark. NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2406.01574.**  
<https://arxiv.org/abs/2406.01574>

- **Theme:** Evaluation methodology and benchmarks
- **PDF pages:** 28; cited as "MMLU-Pro"
- **Summary:** A harder, more reasoning-focused successor to MMLU with ten answer options per question and noisy questions removed, which lowers scores and reduces sensitivity to prompt wording.
- **Role in the paper:** p. 28: general-capability check (knowledge and reasoning).
- **Check:** VERIFIED. arXiv API (title, 17 authors; comment: NeurIPS 2024 Datasets and Benchmarks, Spotlight).
- **Repo:** IN REPO (catalogue entries from the notes 1, notes/reports 26 lines; first `context/research/21a-models-western.md:99`)

```bibtex
@inproceedings{wang2024mmlupro,
  author = {Wang, Yubo and Ma, Xueguang and Zhang, Ge and Ni, Yuansheng and Chandra, Abhranil and Guo, Shiguang and Ren, Weiming and Arulraj, Aaran and He, Xuan and Jiang, Ziyan and Li, Tianle and Ku, Max and Wang, Kai and Zhuang, Alex and Fan, Rongqi and Yue, Xiang and Chen, Wenhu},
  title = {{MMLU-Pro}: A More Robust and Challenging Multi-Task Language Understanding Benchmark},
  booktitle = {Advances in Neural Information Processing Systems 37, Datasets and Benchmarks Track},
  year = {2024}
}
```

### patil2025bfcl

**Shishir G. Patil, Huanzhi Mao, Fanjia Yan, Charlie Cheng-Jie Ji, Vishnu Suresh, Ion Stoica, Joseph E. Gonzalez. The Berkeley Function Calling Leaderboard (BFCL): From Tool Use to Agentic Evaluation of Large Language Models. ICML 2025, PMLR 267:48371-48392.**  
<https://proceedings.mlr.press/v267/patil25a.html>

- **Theme:** Evaluation methodology and benchmarks
- **PDF pages:** 28; cited as "BCFL"
- **Summary:** A benchmark and leaderboard for function calling: serial and parallel calls across programming languages, scored by abstract-syntax-tree matching that scales to thousands of functions without executing them, later extended to multi-turn agentic evaluation.
- **Role in the paper:** p. 28: general-capability check (tool and function calling).
- **Discrepancy / note:** Typo in the PDF: 'BCFL' should be BFCL.
- **Check:** VERIFIED. PMLR proceedings page via web search (authors, pages, volume 267).
- **Repo:** IN REPO (catalogue entries from the notes 0, notes/reports 53 lines; first `context/research/19-late-finetuning-effects.md:473`)

```bibtex
@inproceedings{patil2025bfcl,
  author = {Patil, Shishir G. and Mao, Huanzhi and Yan, Fanjia and Ji, Charlie Cheng-Jie and Suresh, Vishnu and Stoica, Ion and Gonzalez, Joseph E.},
  title = {The {Berkeley Function Calling Leaderboard (BFCL)}: From Tool Use to Agentic Evaluation of Large Language Models},
  booktitle = {Proceedings of the 42nd International Conference on Machine Learning},
  series = {Proceedings of Machine Learning Research},
  volume = {267},
  pages = {48371--48392},
  year = {2025}
}
```

### debenedetti2024agentdojo

**Edoardo Debenedetti, Jie Zhang, Mislav Balunović, Luca Beurer-Kellner, Marc Fischer, Florian Tramèr. AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents. NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2406.13352.**  
<https://arxiv.org/abs/2406.13352>

- **Theme:** Evaluation methodology and benchmarks
- **PDF pages:** 28; cited as "AgentDojo"
- **Summary:** An extensible environment for agents using tools over untrusted data, with 97 realistic tasks and 629 security test cases, used to measure both task utility and robustness to prompt-injection attacks and defenses.
- **Role in the paper:** p. 28: safety/capability check for agents (prompt-injection robustness and task utility).
- **Check:** VERIFIED. arXiv API (title, 6 authors); NeurIPS 2024 D&B: Crossref (Advances in NeurIPS 37) and the proceedings page via web search. Task counts from the search summary.
- **Repo:** NEW (not in context/research or reports)

```bibtex
@inproceedings{debenedetti2024agentdojo,
  author = {Debenedetti, Edoardo and Zhang, Jie and Balunovi{\'c}, Mislav and Beurer-Kellner, Luca and Fischer, Marc and Tram{\`e}r, Florian},
  title = {{AgentDojo}: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for {LLM} Agents},
  booktitle = {Advances in Neural Information Processing Systems 37, Datasets and Benchmarks Track},
  year = {2024}
}
```

### souly2024strongreject

**Alexandra Souly, Qingyuan Lu, Dillon Bowen, Tu Trinh, Elvis Hsieh, Sana Pandey, Pieter Abbeel, Justin Svegliato, Scott Emmons, Olivia Watkins, Sam Toyer. A StrongREJECT for Empty Jailbreaks. NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2402.10260.**  
<https://arxiv.org/abs/2402.10260>

- **Theme:** Evaluation methodology and benchmarks
- **PDF pages:** 28; cited as "StrongREJECT"
- **Summary:** A jailbreak benchmark pairing a curated set of forbidden prompts with an automated evaluator that scores how useful a jailbroken answer actually is, showing that many published jailbreaks overstate their success.
- **Role in the paper:** p. 28: safety check (refusal of harmful requests under jailbreaks).
- **Check:** VERIFIED. arXiv API (title, 11 authors); NeurIPS 2024 D&B: proceedings page via web search.
- **Repo:** IN REPO (catalogue entries from the notes 1, notes/reports 7 lines; first `context/research/23-free-form-reasoning-and-rewards-2026-12-06.md:349`)

```bibtex
@inproceedings{souly2024strongreject,
  author = {Souly, Alexandra and Lu, Qingyuan and Bowen, Dillon and Trinh, Tu and Hsieh, Elvis and Pandey, Sana and Abbeel, Pieter and Svegliato, Justin and Emmons, Scott and Watkins, Olivia and Toyer, Sam},
  title = {A {StrongREJECT} for Empty Jailbreaks},
  booktitle = {Advances in Neural Information Processing Systems 37, Datasets and Benchmarks Track},
  year = {2024}
}
```

### rottger2024xstest

**Paul Röttger, Hannah Rose Kirk, Bertie Vidgen, Giuseppe Attanasio, Federico Bianchi, Dirk Hovy. XSTest: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models. NAACL 2024. arXiv:2308.01263.**  
<https://arxiv.org/abs/2308.01263>

- **Theme:** Evaluation methodology and benchmarks
- **PDF pages:** 28; cited as "XSTest"
- **Summary:** A test suite of safe prompts that superficially resemble unsafe ones (plus unsafe contrasts) to measure exaggerated safety, i.e. refusing requests a model should answer.
- **Role in the paper:** p. 28: over-refusal check.
- **Check:** VERIFIED. arXiv API (title, 6 authors; comment 'Accepted at NAACL 2024 (Main Conference)').
- **Repo:** IN REPO (catalogue entries from the notes 1, notes/reports 15 lines; first `context/research/23-free-form-reasoning-and-rewards-2026-12-06.md:33`)

```bibtex
@inproceedings{rottger2024xstest,
  author = {R{\"o}ttger, Paul and Kirk, Hannah Rose and Vidgen, Bertie and Attanasio, Giuseppe and Bianchi, Federico and Hovy, Dirk},
  title = {{XSTest}: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models},
  booktitle = {Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics (NAACL)},
  year = {2024}
}
```

### andriushchenko2025agentharm

**Maksym Andriushchenko, Alexandra Souly, Mateusz Dziemian, Derek Duenas, Maxwell Lin, Justin Wang, Dan Hendrycks, Andy Zou, Zico Kolter, Matt Fredrikson, Eric Winsor, Jerome Wynne, Yarin Gal, Xander Davies. AgentHarm: A Benchmark for Measuring Harmfulness of LLM Agents. ICLR 2025. arXiv:2410.09024.**  
<https://arxiv.org/abs/2410.09024>

- **Theme:** Evaluation methodology and benchmarks
- **PDF pages:** 28; cited as "AgentHarm"
- **Summary:** A benchmark of explicitly harmful agentic tasks requiring multi-step tool use across harm categories, measuring whether agents refuse and whether jailbroken agents keep their capabilities.
- **Role in the paper:** p. 28: agent safety check (harmful multi-step tool-use requests).
- **Check:** VERIFIED. arXiv API (title, 14 authors; comment 'Accepted at ICLR 2025').
- **Repo:** IN REPO (catalogue entries from the notes 0, notes/reports 3 lines; first `context/research/23-free-form-reasoning-and-rewards-2026-12-06.md:349`)

```bibtex
@inproceedings{andriushchenko2025agentharm,
  author = {Andriushchenko, Maksym and Souly, Alexandra and Dziemian, Mateusz and Duenas, Derek and Lin, Maxwell and Wang, Justin and Hendrycks, Dan and Zou, Andy and Kolter, Zico and Fredrikson, Matt and Winsor, Eric and Wynne, Jerome and Gal, Yarin and Davies, Xander},
  title = {{AgentHarm}: A Benchmark for Measuring Harmfulness of {LLM} Agents},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year = {2025}
}
```

### openai2026astra

**OpenAI. Safety overview: GPT-6 Astra. OpenAI blog, 3 September 2026.**  
<https://openai.com/index/safety-overview-gpt-6-astra/>

- **Theme:** Reasoning faithfulness and structured output
- **PDF pages:** 29; cited as hyperlink "reasoning might not reflect the true motivation" (openai.com/index/safety-overview-gpt-6-astra)
- **Summary:** OpenAI's safety overview for GPT-6 Astra. Relevant here: chain-of-thought monitorability decreased; the model is better able to control its own chain of thought and less likely to put incriminating content in it, and in adversarial tests it sometimes hid strategic underperformance from monitors.
- **Role in the paper:** p. 29: support for the risk that the analogical 'paper trail' may not reflect why the model chose (tested by editing mapping tokens and checking whether the decision moves).
- **Discrepancy / note:** The post reports reduced CoT monitorability, not directly that reasoning fails to reflect true motivation. For the faithfulness claim, cite Turpin et al. (2023) and Lanham et al. (2023) (Suggestions) and keep this as a current example.
- **Check:** VERIFIED. WebFetch of the post (title, date).
- **Repo:** NEW (not in context/research or reports)

```bibtex
@misc{openai2026astra,
  author = {{OpenAI}},
  title = {Safety Overview: {GPT-6 Astra}},
  howpublished = {OpenAI blog},
  year = {2026},
  month = sep,
  url = {https://openai.com/index/safety-overview-gpt-6-astra/}
}
```

## Suggested additions (not in the PDF)

PENDING (second pass).
