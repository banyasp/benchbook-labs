# Peter's musings for the paper — verbatim

Peter (2026-12-17): "make sure you're catching all of these musings as much as possible. Please record the original
quotes from what I'm saying into some Markdown file somewhere, so that the high-signal, no-noise, exact original
information gets recorded somewhere as I talk you through my musings."

Rules for this file: quotes are copied exactly as Peter typed or dictated them (dictation artefacts kept); append only,
newest at the bottom; each entry dated in ET; a structured synthesis lives in the notebook's Paper pack, not here. Context
lines in *italics* are Claude's, not Peter's.

---

## 2026-12-17, about 12:50 PM ET — equities barely matter in context; values at the training level

*Context: val, base Granite with the box prompt and a case served: should-follow 89.0 with equities vs 88.6 without
(no-equities run partial), should-depart 17.1 vs 15.6 (`results/pairs-v1/eval-val/paper-val/paper-val.json`, 12:41 PM
refresh). Earlier, H0 (no case): E1 − E0 = −2.0 [−8.3, +4.3].*

> The finding you show that equities barely matter is fantastic. That's something we can talk about.
>
> Right now, the ability to instill values exists entirely at the training level, because how is an end deployer supposed
> to be able to instill abstractions like values (which only manifest downstream through behaviors and predispositions and
> preferences)? It's hard to do. We can argue that you can't really do that just by listing it in context.
>
> In fact, can you spin up a subagent to look into whether people have explored doing this, like how listing values in
> context affects the model? It would be neat if there was a published result that we could cite, and then we could say,
> "That group found that we reproduced it." This demonstrates that, under the current paradigm, it's very hard for end
> deployers to have a role in affecting the values that their models work under.
>
> Once you teach the model to actually go through the process of enumerating facts and considerations (which is how the
> scenario affects the equities that have been explicitly articulated by the deployer), now the model is making decisions
> specifically with respect to those equities that the deployer mentioned. Now the values matter because the model is
> being told how to apply those values, those equities, into its decision-making process, and then training actually
> instills that corrigibility and discernment.
>
> I think this is really important. This is a really, really key piece. Thank you for informing me about those findings,
> and in the paper pack, please add what I just spoke about in there.

## 2026-12-17, about 12:50 PM ET — the paper's direction: analogical reasoning over values installation; alignment at the edge

> Also, as results come in, every so often, I'd like you to have your sub-agent, or a sub-agent, try and do some analysis.
> Look at the numbers in different ways: by family, by models, by arms, different ways of arranging the data and thinking
> about it. Have it do some data analysis and data exploration, trying to derive interesting insights, quantitative
> insights that lend towards intuitions or takeaways, etc. Things like that.
>
> I think, as another piece, the direction that this paper is proposing is to move training towards analogical reasoning
> and a little bit away from values installation. This is because we show that if you do that and you prompt a model with
> what you care about, and if you serve a reference case that demonstrates how you'd work through a scenario through the
> frame of those things you care about, then the model is actually able to carry out the deployers' tradecraft, values,
> and decision-making process in a way that the model just wasn't able to do unless you did all three of those. That's
> what this paper shows.
>
> Just like we're showing those different candidate model configurations with the T0, P0, E0, that sort of thing, for
> those five different types, we're evaluating on these different arms. We're finding that if you train and you prompt
> with equities and you serve cases, then alignment performance goes up. That provides evidence for the ideological or
> philosophical argument that we should devolve alignment responsibility, or we should at least, when we're doing
> training of models, do it in such a way that we empower end deployers: if they want to go through the effort to install
> the harness, curate their set of cases, and articulate their equities and stuff like that. If the end user wants to do
> that, then make our models corrigible and discerning in order to accommodate that.
>
> Of course, I don't think the Frontier Labs are necessarily going to stop trying to do alignment training themselves.
> But I think it's important that the research community understands that it is possible for us to do alignment at the
> edge, and it doesn't only have to be the purview of the Frontier Labs, who get to decide what is the right and wrong way
> to make a decision, things like that.

*Claude's note on evidence status (to keep the paper honest): "only all three together work" is Peter's framing. What
the data currently support on VAL: equities alone ≈ no effect (H0; E0-with-case partial); a served case alone makes
untrained models copy (H2/H3); training lifts should-depart by about 70 points (H5). A trained model WITHOUT equities has
not been run, so "equities matter once trained" is not yet tested; see the paper pack's evidence table. Test results are
pending.*

## Earlier musings (2026-12-16/17), from the conversation, verbatim where available

> "the worst-case scenario is to do nothing" (2026-12-16, on proactive work)

> "There's no point in crossing it, because if you train on p0 and then test on p1, that's just pointless." (2026-12-17
> ~11 AM ET, on candidates)

> "We didn't train it with the box prompt, and so we're not going to evaluate it with the box prompt. It's okay if they
> see slightly different prompts at inference because this is harness model co-design." (2026-12-17, shortly before
> 11:02 AM ET)

> "the point of the box prompt is just for untrained models that are too unreliable to put their answer in a readable
> place." (2026-12-17, shortly before 11:11 AM ET)

> "the model has to be good at all of the arms, not just that particular group." (2026-12-17 ~10 AM ET, on H4–H6)

## 2026-12-17, about 12:53 PM ET — no equity ablation on trained models

*Context: Claude proposed evaluating the trained model with its equities list removed (T1·P0·E0, eval only, no
training) to test "equities matter once trained".*

> We're not going to run training without the equities because, fundamentally, the structure of reasoning that we're
> training includes equities. We're not going to remove them because then that's out of distribution for the model
> harness co-design that we're training, so don't worry about that.

## 2026-12-17, about 1:06 PM ET — should-ignore is do-no-harm; DailyDilemmas; Right vs. Right withdrawn

*Context: val H5 on should-ignore (unrelated cases) +5.4, CI spans 0; literature search found DailyDilemmas (Chiu et al.,
ICLR 2025) and a contradicting paper, Right vs. Right (Yuan et al.).*

> Yeah, this is fine. This is actually totally acceptable. The point of the training is not to make the model better at
> making decisions when the case is unrelated. What we want to show is that the model performance doesn't get worse, and
> it doesn't just overcopy. It's not overly affected by unrelated cases. That way, it's a wash. It's like a do-no-harm
> thing, whereas we get the benefit when the case actually offers some insight, and then we can make use of it. That's
> the purpose here.

> This is an incredible find. Yes, exactly. This is what I want to talk about, because the ideological argument is that,
> without training, these models are not set up to allow the users to influence and steer prioritization and weighing of
> different values and options.

> It looks like the paper you said is against us actually was withdrawn, so I don't think we need to put any credence
> into that.

*Peter's screenshot: the AAMAS 2026 listing of "Right vs. Right: Evaluating How LLMs Handle Ethical Dilemmas" (Yuan,
Murukannaiah, Singh; DOI 10.65109/IKOT9584) is marked WITHDRAWN.*

## 2026-12-17, about 2:09 PM ET — the paper structure Peter is running with

> Okay, here's the paper structure that I think I'd like to go with, and we can tweak this over time as necessary.
> Here's what I'm running with. It's a little bit different than the one that you proposed. We'll start with the
> introduction as a big category. Under there, we'll have:
> * Motivation, which is who aligns.
> * Values in context: don't steer.
> * The served case gets copied.
> * I'll mention my solution, which is that values plus case, plus train, makes a big difference.
> * A contributions list, explicitly enumerating what the key findings are that I offer to the academic community here,
>   and then, in the latter, as a clear enumerated list, articulating the different candidates that we're going to show.
>
> Then we're going to jump into problem construction and system, or proposed system. I might rework that name, but in
> here we'll have:
> * The setting, which includes what the agent, trace, decision point, deployer, harness, options, and all that are.
> * What the harness injects, which is how we articulate the equities list as well as what's in a case: FKWV phi.
> * What model we show, what the model is supposed to say next with our YAML template for FK, the question and options,
>   whether it governs, whether the case governs it or not, WV, the relation, and all that.
>
> Then we mention how we're going to score only the verdict. Actually, maybe that doesn't belong. It's probably worth
> mentioning there, maybe in passing, not in much detail, but just saying we're trying to impose this reasoning
> structure. Ultimately, when we're doing evaluations, we're rewarding just getting it right. That way, we have a clean
> signal, rather than, like, my prior is that this sort of structured reasoning will help, but we don't want to bake
> that into the evaluation. Maybe we can mention that there. Maybe we move that down below to the evaluation section.
> Let me know what you think. Anyway, next up in there, you have: we allude to the case trace relations and families.
> Again, I don't think that needs to be in here. I think that should go down lower in the section about data, because
> here we're just defining basically the harness infrastructure and what's in a case and what the model is supposed to
> say. Once we go to data, we talk about:
> * the corpus and the ingest pipeline, which takes us from the raw data to cases X
> * the perturbation operators, how we go from cases X to cells X1, X2
> * the cell solvers with the code and the LLMs that build that into an actual training example
> * of course, the trace and case rendering operators
>
> All that sort of stuff goes into data. Maybe in there is where it makes sense, because that's where we're defining
> the perturbation operators, and the perturbation operators are an exact match to how we define the relations and the
> families. I think:
> 1. We should introduce the perturbation operators.
> 2. We should say this yields these relationships, these families.
>
> I think that should be in there rather than in the problem construction and system. That's where we can talk about
> it, because we're doing this based on a corpus rather than on having people respond. We can't just make alterations
> to cases and then have our human labelers give us new answers. All of it needed to be true by construction, and
> that's how we did all that. Anyway, the next big section is training, where we just say it's LoRA SFT, and then maybe
> we talk a little bit about the data mixture, mention we considered RLVR, and then why we decided not to proceed with
> RLVR. Then we go into evaluation. We talk through the candidate models, with whether or not it has equities or prompts
> or traces, all that. Whatever statistics we're using, we define those loosely, and then pre-registration and test
> holdout to make clear that we're not training or doing validation and then improvements on the test set, keeping that
> separate. Then we go into the big results section. I agree with the subsections each being like a takeaway:
> * Listed values don't steer alone, and we show the evidence of that.
> * Case alone gets copied.
> * Prompt instruction helps, but it's limited.
> * Training helps a lot.
> * Side effects.
>
> If we find other results as we're getting in the data, that can be tweaked a bit. Then we go to limitations,
> conclusions, impact AI use. I'm not sure exactly what should go in the conclusion section, except maybe that's where
> we take it back up to the high level, like philosophical abstraction, ideological thing about this. It's probably a
> super quick paragraph. It just says we show that if model trainers train analogical reasoning with corrigibility and
> discernment, then they can devolve alignment (or at least some part of alignment, greater responsibility over
> alignment) down to end deployers who wish to steer models. This has all sorts of benefits that I guess I'll already
> have said in the intro, but the conclusion just wraps that up again and then says our results show that it's state of
> the art because we exceed, at least within the class of small models. I don't want to pay to run Astra and Fable on
> this. That's too expensive, but within the small models, if we can prove that this works already, then great news.
> Then we show that we've made a substantive contribution. Anyway, Claude, now what I'd like you to do is in Overleaf,
> within the section folder. I know I told you don't usually edit there, but for now, you can. I want you to create the
> files for each of those sections, just so I have the text files already built, and then go into main.txt and put all
> those insert lines, whatever, so that it goes and points to those sections. Tee them up just so that now I can proceed
> and go in and write all those without having to manually create those files. Also, I want you to start drafting up
> those sections within the council folder. Sounds good, and then I'm going to start writing, and I'll take inspiration
> from your council folder.
