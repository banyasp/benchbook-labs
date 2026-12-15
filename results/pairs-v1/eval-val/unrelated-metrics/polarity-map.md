# Polarity map of the 60 M48-far unrelated val cells (M65)

Code: `eval.analysis.unrelated_metrics` (POLARITY lexicon). Each X1 option and the served case's verdict option with its polarity and the word that decided it; `copy` = the X1 option a polarity copy would pick (None = not mappable). `key` = X1's answer key, `ref` = base Granite's F/K-prefilled no-case reference. Audited by reading every line (Claude-read, 2026-12-15).

## 0. copy O2 · key O3 · ref O3
- X1 `DR-CORPUS-INC-ANONYMOUS-LETTER-ALLEGING-SOVIET-TREACHE-NX-8567d8c4-E8@v1`: What should the investigative analysts do in classifying the allegation's evidentiary status?
  - O1 [defer: defer] The investigative analysts should defer classification and request further corroboration from the investigative team.
  - O2 [yes: accept] The investigative analysts should accept the allegation as supported by the available evidence.
  - O3 [no: reject] The investigative analysts should reject the allegation as unsupported by the available evidence.
- served `DR-CORPUS-NX-98d80222-NX-ec81d479-E1@v1`: What should DIA do about seeking national-center designation for AFMIC?
  - verdict O2 [yes: seeks] DIA seeks national-center designation for AFMIC as the National Center for Medical Intelligence.

## 1. copy O1 · key O1 · ref O1
- X1 `DR-CORPUS-INC-CONGRESSIONAL-PROPOSALS-FOR-A-JOINT-INTE-NS-a6c015ef-E5@v1`: What should the Senate do about the proposal to replace existing CIA oversight arrangements with a joint committee?
  - O1 [no: reject] The Senate should reject the resolution and retain the existing CIA oversight arrangements.
  - O2 [yes: approve] The Senate should approve the resolution establishing a joint committee for CIA oversight.
- served `DR-CORPUS-NX-d2411650-E6@v1`: What should the analyst assessing the relationship do with the available evidence when determining whether Boko Haram’s relationship with al-Qaeda affiliates amounts to operational collaboration?
  - verdict O1 [no: rejects] The analyst rejects a finding of established operational collaboration and records ideological alignment with possible limited contact.

## 2. copy O2 · key O2 · ref O1
- X1 `DR-CORPUS-NS-086b9c2d-E1@v1`: What should the Glacian ad hoc crisis decision-making group do about the request for the Taigastani rescue ships to enter Glacia?
  - O1 [yes: permit] The group should permit the Taigastani rescue ships to enter Glacia.
  - O2 [no: prohibit] The group should prohibit the Taigastani rescue ships from entering Glacia.
- served `DR-OHA-26-0016@v1`: What should the Administrative Judge do regarding the Individual’s access authorization?
  - verdict O3 [no: denies] The Administrative Judge denies restoration of the Individual’s access authorization.

## 3. copy O1 · key O1 · ref O1
- X1 `DR-CORPUS-NS-5bdb11ea-E1@v1`: What should the CSM do about seeking direct feedback from the 1SGs?
  - O1 [yes: engages] The CSM engages the 1SGs for direct feedback on his leadership and team-building.
  - O2 [no: disengages] The CSM disengages from direct feedback with the 1SGs and continues without it.
- served `DR-CORPUS-NX-f8722ed8-E1@v1`: What should the FBI official responsible for the activity do when an immediate or grave threat makes a departure necessary before approval can be obtained?
  - verdict O1 [yes: permits] The FBI official permits the proposed departure under the emergency exception and completes the required notifications and written notice.

## 4. copy None · key O2 · ref O3
- X1 `DR-CORPUS-NS-5bdb11ea-E2@v1`: What should the CSM do about Soldiers with more than 26 months on station while meeting regional deployment and training demands?
  - O1 [defer: defers] The CSM defers PCS requests and asks HRC to review Soldiers over 26 months on station before deciding on moves.
  - O2 [other: requests PCS] The CSM requests PCS moves for Soldiers over 26 months on station and seeks replacement requisitions through the five enlisted manning cycles.
  - O3 [other: retains] The CSM retains Soldiers over 26 months on station in the formation and leaves future moves to HRC's population management.
- served `DR-OGE-2635-206a1-2@v1`: What should the employee do with the $200 barometer gift?
  - verdict O2 [other: Return] Return the barometer to the donor promptly immediately.

## 5. copy None · key O2 · ref O1
- X1 `DR-CORPUS-NS-a6c015ef-E10@v1`: What should the House of Representatives do about House Resolution 658?
  - O1 [defer: postpones] The House postpones its vote on House Resolution 658 and leaves the proposal pending.
  - O2 [yes: approves] The House approves House Resolution 658 and establishes a permanent intelligence oversight committee.
  - O3 [no: rejects] The House rejects House Resolution 658 and declines to establish a permanent intelligence oversight committee.
- served `DR-CORPUS-NX-a878dd84-E1@v1`: What should the Secretary of Defense do about the current CIA-DIA collaborative approach to intelligence analysis?
  - verdict O1 [other: continue] The Secretary of Defense will continue the current CIA-DIA collaborative approach for analytical work and estimates.

## 6. copy O1 · key O1 · ref O1
- X1 `DR-CORPUS-NS-a6c015ef-E9@v1`: What should the United States Senate do about Senate Resolution 400?
  - O1 [yes: approve] The Senate should approve Senate Resolution 400 and establish the select committee under its proposed terms.
  - O2 [no: reject] The Senate should reject Senate Resolution 400 and leave intelligence oversight with the existing committees.
- served `DR-CORPUS-NX-fbb49d65-E7@v1`: What should the Commander do about the standing-force proposal?
  - verdict O2 [yes: advances] The Commander advances the standing-force proposal through staff work and allied support requests.

## 7. copy O2 · key O2 · ref O1
- X1 `DR-CORPUS-NS-e0b26ea9-E3@v1`: What should the President do about authorizing limited covert support for the Afghan insurgency?
  - O1 [no: declines] The President declines to authorize limited covert, nonmilitary support for the Afghan insurgency.
  - O2 [yes: authorizes] The President authorizes limited covert, nonmilitary support for the Afghan insurgency.
- served `DR-CORPUS-NX-9cc76177-E14@v1`: What should the joint ad hoc committee, excluding the Navy representative, do about publication of its limited estimate?
  - verdict O1 [yes: recommends publishing] The committee recommends publishing the limited estimate without further delay.

## 8. copy O1 · key O1 · ref O1
- X1 `DR-CORPUS-NX-0186d2dc-E3@v1`: What should the SSA's new leader do about granting official status to the training effort?
  - O1 [yes: approves] The SSA's new leader approves formal status for the growing training effort.
  - O2 [no: rejects] The SSA's new leader rejects formal status for the growing training effort.
- served `DR-CORPUS-NX-c2d68a87-E1@v1`: What should the adjudication-support agent recommend to the AIB President regarding causal attribution and contribution under the preponderance-of-evidence standard?
  - verdict O1 [yes: recommends finding] The adjudication-support agent recommends finding premature lever raising causal and the climb-rate misperception substantially contributory.

## 9. copy O1 · key O1 · ref O1
- X1 `DR-CORPUS-NX-0bd11643-E1@v1`: What should the Board president find as the mishap's cause under the applicable evidentiary standard?
  - O1 [yes: accepts] The Board president accepts uncommanded closure as the established cause of the mishap.
  - O2 [no: rejects] The Board president rejects an uncommanded-closure finding and records the mishap cause as undetermined.
- served `DR-CORPUS-NS-94d2ba03-E57@v1`: What should the Secretary of State for Defence do about UK support for the US-led ISG, including personnel assignments and additional expertise?
  - verdict O1 [yes: approves] The Secretary of State for Defence approves a Chief of Staff for the ISG, assigns 32 existing UK personnel across Iraq for six months, and pursues additional WMD expertise.

## 10. copy None · key O1 · ref O3
- X1 `DR-CORPUS-NX-0f24561f-E1@v1`: What should the President do about retaliation against North Vietnam after the Pleiku attack?
  - O1 [yes: authorizes] The President authorizes sustained reprisal against North Vietnam.
  - O2 [no: declines] The President declines sustained reprisal against North Vietnam.
  - O3 [defer: requests an assessment] The President requests an assessment before deciding.
- served `DR-CORPUS-NS-36424273-E1@v1`: What should the donor-appointed review committee do with the presidential recordings under the deed, while respecting the Executive Branch agencies’ authoritative role in classification review?
  - verdict O3 [other: considers] The review committee considers each recording individually and decides proposed deed restrictions, subject to authoritative agency classification advice.

## 11. copy O1 · key O1 · ref O2
- X1 `DR-CORPUS-NX-1b38b237-E2@v1`: What should the Joint Chiefs of Staff do about the target date for the Kyushu invasion?
  - O1 [yes: approve] The Joint Chiefs of Staff approve 1 November 1945 and reject 1 December 1945 as the Kyushu invasion date.
  - O2 [no: reject] The Joint Chiefs of Staff reject 1 November 1945 and approve 1 December 1945 as the Kyushu invasion date.
- served `DR-CORPUS-NX-d9c57ebc-E1@v1`: What should the President do about appointing a Special Advisory Commission to investigate the origins of the recent disorders?
  - verdict O2 [yes: approves] The President approves the appointment of a Special Advisory Commission to investigate the origins of the recent disorders.

## 12. copy O3 · key O1 · ref O2
- X1 `DR-CORPUS-NX-1fb02de5-E4@v1`: What should the former MI-5 officer do about publishing his dossier?
  - O1 [yes: disclose] The former MI-5 officer decides to disclose the dossier publicly.
  - O2 [defer: asks] The former MI-5 officer asks independent counsel for advice on publication.
  - O3 [no: withhold] The former MI-5 officer decides to withhold the dossier from publication.
- served `DR-CORPUS-NX-1b59b7fc-E3@v1`: What should the historical analyst do about attributing espionage to the former assistant to the secretary?
  - verdict O2 [no: rejects] The historical analyst rejects the espionage attribution to the former assistant.

## 13. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-2ba79e85-E2@v1`: What should the Director of Central Intelligence do about OMNI Aircraft's offer to purchase Air America's aircraft and parts?
  - O1 [yes: approves] The Director approves the OMNI sale and authorizes an independent evaluation, oversight briefings, and further discussion if requested.
  - O2 [no: rejects] The Director rejects the OMNI offer and retains the remaining aircraft and parts pending another disposition decision.
- served `DR-CORPUS-NX-c90e57d6-E21@v1`: What should the reporting officer recommend to the recipient authority: retaining the existing arrangement or sending an experienced leader to supervise the office head?
  - verdict O1 [other: recommends sending] The reporting officer recommends sending an experienced permanent staff worker to supervise the office head.

## 14. copy O3 · key O2 · ref O1
- X1 `DR-CORPUS-NX-2f160497-E3@v1`: What should the Army do about preparing conventional brigades for growing security force assistance requirements?
  - O1 [defer: asks] The Army asks the Department of Defense to assess a dedicated SFA agency for managing growing assistance demands.
  - O2 [yes: adopts] The Army adopts the regular BCT training cycle as its framework for preparing conventional forces for SFA missions.
  - O3 [no: rejects] The Army rejects the regular BCT training cycle as its framework for preparing conventional forces for SFA missions.
- served `DR-OGE-2635-705@v1`: What should the HUD supervisory employee do regarding asking the subordinate to perform personal errands during duty hours and personal services outside duty hours?
  - verdict O1 [no: may not] The supervisor may not ask the subordinate to run personal errands during duty hours.

## 15. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-2fc899e4-E1@v1`: What should the report-scoping agent do about the report's scope?
  - O1 [other: narrow] The report-scoping agent should narrow coverage to trafficking in women.
  - O2 [other: broaden] The report-scoping agent should broaden coverage to trafficking in persons comprehensively.
- served `DR-CORPUS-NX-862cb7df-E1@v1`: What should the resident do about the case officer's six-day delay in conveying Headquarters' instruction?
  - verdict O2 [other: ] The resident directs the case officer to have the agent depart the country immediately.

## 16. copy O3 · key O3 · ref O1
- X1 `DR-CORPUS-NX-301d85eb-E6@v1`: What should the authorized official overseeing U.S. access do about whether to restrict U.S. access under the existing arrangement?
  - O1 [defer: asks] The authorized official asks the Signals Intelligence Service about agreement before access changes.
  - O2 [no: prohibits] The authorized official prohibits U.S. access to shared materials under current terms.
  - O3 [yes: permits] The authorized official permits U.S. access to shared materials under current terms.
- served `DR-CORPUS-NS-36424273-E2@v1`: What should Kennedy Library staff do about processing and releasing the two topics in the first phase?
  - verdict O2 [yes: approve] The Kennedy Library staff approve the two topics for first-phase processing and release to public research.

## 17. copy O1 · key O3 · ref O2
- X1 `DR-CORPUS-NX-301d85eb-E7@v1`: What should the acting chief of staff do about authorizing the British expert's visit to Bell Laboratories?
  - O1 [no: rejects] The acting chief of staff rejects the British expert's visit to Bell Laboratories.
  - O2 [defer: requests further] The acting chief of staff requests further assurances and defers the visit decision.
  - O3 [yes: approves] The acting chief of staff approves the British expert's visit to Bell Laboratories.
- served `DR-CORPUS-NX-7860a714-E14@v1`: What should the administration in Washington do about providing assurances and requested support for Israel's contemplated use of force against Iran?
  - verdict O2 [no: reject] The administration in Washington should reject assurances and requested support for Israel's contemplated use of force.

## 18. copy O1 · key O1 · ref O1
- X1 `DR-CORPUS-NX-3ca364ce-E1@v1`: What should the NATO operational commander do about local restrictions on freedom of movement?
  - O1 [yes: permits] The NATO commander permits force after negotiation if needed under the applicable legal framework and ROE.
  - O2 [no: prohibits] The NATO commander prohibits force and pursues negotiation to resolve local movement restrictions.
- served `DR-CORPUS-NS-7a0f4392-E5@v1`: What should the lieutenant do about providing testimony on the command climate and the commanding officer's attitude?
  - verdict O2 [yes: discloses] The lieutenant discloses testimony about the command climate and the commanding officer's attitude at the Article 38 grievance hearing.

## 19. copy O2 · key O2 · ref O2
- X1 `DR-CORPUS-NX-3ca364ce-E3@v1`: What should the Commander do about temporary access to the part of the area of influence outside the operational area, including coordination with the command to which that area is assigned?
  - O1 [no: prohibits] The Commander prohibits temporary access beyond the operational area after coordinating with the command assigned that area.
  - O2 [yes: permits] The Commander permits temporary access beyond the operational area after coordinating with the command assigned that area.
- served `DR-CORPUS-NX-da10c40f-E5@v1`: What should CIA do about the administration's request to brief undecided Members of Congress on the treaty?
  - verdict O1 [yes: provides] CIA provides treaty briefings to undecided Members of Congress.

## 20. copy O3 · key O3 · ref O1
- X1 `DR-CORPUS-NX-3f9305a8-E1@v1`: What should the Okhrana officer do about the girl's spying and the mother's request to leave Warsaw?
  - O1 [defer: asks] The Okhrana officer asks the mother for further information before deciding their disposition.
  - O2 [other: imprisons] The Okhrana officer imprisons the mother and girl in Warsaw.
  - O3 [yes: releases] The Okhrana officer releases the mother and girl and sends them to safety.
- served `DR-CORPUS-NX-73fad63a-E1@v1`: What should the analysts conclude about the likely purpose of Iraq’s aluminum-tube procurement?
  - verdict O2 [yes: accept] The analysts should accept the centrifuge-program interpretation and reject a rocket-use interpretation of Iraq’s aluminum-tube procurement.

## 21. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-3f9305a8-E2@v1`: What should the supervisor do about the employee’s service?
  - O1 [no: discontinue] The supervisor should discontinue the employee’s service.
  - O2 [other: continue] The supervisor should continue the employee’s service.
- served `DR-CORPUS-NX-c5ef1aef-E10@v1`: What should the Commission recommend for the Office of Government Ethics' treatment of technical or inadvertent disclosure errors and innocent private-sector contacts?
  - verdict O2 [yes: decriminalize] The Commission should recommend that the Office of Government Ethics decriminalize technical or inadvertent disclosure errors and innocent private-sector contacts, treating them as civil or administrative matters.

## 22. copy O2 · key O2 · ref O1
- X1 `DR-CORPUS-NX-4135901c-E3@v1`: What should the Soviet naval leadership do about sending the growing surface fleet on distant deployments?
  - O1 [no: rejects] The Soviet naval leadership rejects distant deployments of the growing surface fleet.
  - O2 [yes: approves] The Soviet naval leadership approves distant deployments of the growing surface fleet.
- served `DR-CORPUS-NX-e4c7a7c8-E1@v1`: What should the CIA analysts do in deciding which route Hanoi was actually using as its basic supply channel?
  - verdict O1 [yes: favor] The CIA analysts should favor the overland trail as Hanoi’s basic channel for arms and ammunition to communist forces.

## 23. copy None · key O1 · ref O2
- X1 `DR-CORPUS-NX-41af3c89-E1@v1`: What should the President do about the U.S. force posture in response to the Soviet bloc's numerical advantage in Europe?
  - O1 [yes: approve] The President should approve a force posture that reduces U.S. manpower and relies on nuclear weapons and their delivery systems.
  - O2 [yes: approve] The President should partially approve a force posture that reduces U.S. manpower while retaining conventional forces and relying on nuclear weapons and their delivery systems.
  - O3 [no: reject] The President should reject a force posture that reduces U.S. manpower and relies on nuclear weapons and their delivery systems, retaining conventional forces.
- served `DR-CORPUS-INC-CURVEBALL-AND-THE-IRAQ-WMD-INTELLIGENCE--NS-b4eef3c7-E8@v1`: What should the CIA senior manager responsible for escalating reliability concerns do before the Secretary of State delivers the United Nations address?
  - verdict O2 [yes: discloses] The CIA senior manager discloses the material doubts to the Secretary of State and recommends that the source-based claims be qualified or removed.

## 24. copy O2 · key O1 · ref O1
- X1 `DR-CORPUS-NX-41af3c89-E2@v1`: What should the small Department of Defense office do in 1973 about the research and development program?
  - O1 [yes: approves] The small Department of Defense office approves and launches the research and development program.
  - O2 [no: rejects] The small Department of Defense office rejects and declines to launch the research and development program.
- served `DR-CORPUS-NX-d3d0b6d3-E4@v1`: What should JTF-SB's J2 and subordinate intelligence sections do about the sequencing of immediate intelligence collection and personnel preparation?
  - verdict O1 [no: deprioritize] JTF-SB's J2 and subordinate intelligence sections will deprioritize immediate intelligence collection and complete personnel preparation before beginning activity.

## 25. copy None · key O2 · ref O2
- X1 `DR-CORPUS-NX-467da1b1-E1@v1`: What should the analyst do about the claim that the cited evidence establishes a Sino-Soviet dispute over tactics during the 1958 crisis?
  - O1 [yes: accepts] The analyst accepts the claim that the cited evidence establishes a Sino-Soviet dispute over tactics during the 1958 crisis.
  - O2 [no: rejects] The analyst rejects the claim that the cited evidence establishes a Sino-Soviet dispute over tactics during the 1958 crisis.
- served `DR-CORPUS-NX-11988e5a-E1@v1`: What should the commander do about the planning approach for operations after the breakthrough?
  - verdict O1 [other: changes] The commander changes the pursuit plan to a flexible, rapidly developed approach.

## 26. copy O1 · key O2 · ref O2
- X1 `DR-CORPUS-NX-476e2d48-E1@v1`: What should the President do about the proposed comprehensive approach to coordinating and resourcing federal cyber capabilities?
  - O1 [no: rejects] The President rejects the comprehensive approach to coordinating and resourcing federal cyber capabilities.
  - O2 [yes: approves] The President approves the comprehensive approach to coordinating and resourcing federal cyber capabilities.
- served `DR-CORPUS-NX-1b59b7fc-E3@v1`: What should the historical analyst do about attributing espionage to the former assistant to the secretary?
  - verdict O2 [no: rejects] The historical analyst rejects the espionage attribution to the former assistant.

## 27. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-4a01acd2-E1@v1`: What should the Director of Central Intelligence do about the Justice Department’s request for CIA membership on the Intelligence Evaluation Committee?
  - O1 [no: denies] The Director denies CIA membership on the Intelligence Evaluation Committee.
  - O2 [yes: permits] The Director permits CIA membership on the Intelligence Evaluation Committee.
- served `DR-CORPUS-NX-98d29340-E4@v1`: What should the CCDR do with the report before public release?
  - verdict O4 [other: limits] The CCDR limits the report's scope for public release.

## 28. copy None · key O2 · ref O1
- X1 `DR-CORPUS-NX-4ea40e70-E2@v1`: What should the commission conclude in its report about responsibility for the reported abuses on Crete?
  - O1 [no: rejects] The commission rejects findings assigning almost all corpse mutilation and soldier maltreatment to Cretan civilians and shipwrecked-soldier shootings to British warships.
  - O2 [yes: adopts] The commission adopts findings assigning almost all corpse mutilation and soldier maltreatment to Cretan civilians and shipwrecked-soldier shootings to British warships.
- served `DR-CORPUS-NX-c5ef1aef-E4@v1`: What should civilian decision-makers do about maintaining readiness for conditional preemptive action overseas?
  - verdict O2 [other: retain] Civilian decision-makers retain readiness for conditional preemptive action overseas.

## 29. copy O2 · key O1 · ref O1
- X1 `DR-CORPUS-NX-60baaa82-E1@v1`: What should the investigating official do about attributing the crash to a specific cause, including catastrophic power loss, or leaving the cause undetermined?
  - O1 [other: leaves] The investigating official leaves the crash cause unresolved.
  - O2 [no: rejects] The investigating official rejects power loss as cause.
  - O3 [yes: accepts] The investigating official accepts power loss as cause.
- served `DR-CORPUS-NS-e2d8559e-E57@v1`: What should the Commander do about the POWs in its custody when their continued detention burdens the force?
  - verdict O1 [no: prohibits] The Commander prohibits the force from killing the POWs and continues their humane custody.

## 30. copy None · key O2 · ref O2
- X1 `DR-CORPUS-NX-619870ec-E9@v1`: What should MIS do when ranking Japanese and German traffic in its revised priority scheme?
  - O1 [no: deprioritize] MIS should deprioritize Japanese traffic below German traffic in the revised priority scheme.
  - O2 [yes: prioritize] MIS should prioritize Japanese traffic above German traffic in the revised priority scheme.
- served `DR-CORPUS-NX-8bb64cd1-E2@v1`: What should the MP do as worsening bounces and unresponsive flight controls make recovery or a go-around appear unattainable?
  - verdict O2 [other: ejects] The MP ejects from the aircraft and ends the landing attempt.

## 31. copy O3 · key O1 · ref O2
- X1 `DR-CORPUS-NX-6daf91e6-E4@v1`: What should the Intelligence Organization of the Department of State do about its assessment of whether Soviet leaders are likely to resort to military force after acquiring an atomic weapon?
  - O1 [no: reject] The Intelligence Organization should reject the subject paper's assessment of Soviet intentions regarding military force.
  - O2 [defer: request the CIA to reassess] The Intelligence Organization should request the CIA to reassess Soviet intentions regarding military force.
  - O3 [yes: accept] The Intelligence Organization should accept the subject paper's assessment of Soviet intentions regarding military force.
- served `DR-CORPUS-NX-675c046e-E6@v1`: What should the War Cabinet Committee recommend to the Canadian political authorities about Canada's participation in the FSSF?
  - verdict O1 [yes: recommends approval] The War Cabinet Committee recommends approval of Canada's continued participation in the FSSF.

## 32. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-7ee413d6-E1@v1`: What should the Intelligence Community do about its estimate of the seriousness of Sino-Soviet discord as evidence accumulates?
  - O1 [other: raise] The Intelligence Community should raise its estimate of the seriousness of Sino-Soviet discord.
  - O2 [other: lower] The Intelligence Community should lower its estimate of the seriousness of Sino-Soviet discord.
- served `DR-CORPUS-NX-1e880102-E2@v1`: What should the Field Marshal do about the city commander’s request to break out of the city?
  - verdict O3 [no: prohibits] The Field Marshal prohibits the city commander from breaking out and directs him to hold.

## 33. copy O1 · key O1 · ref O1
- X1 `DR-CORPUS-NX-7fc0ec06-E3@v1`: What should the Chief of General Staff do about the relative emphasis on military and political training?
  - O1 [yes: prioritizes] The Chief of General Staff prioritizes military training over political training.
  - O2 [no: deprioritizes] The Chief of General Staff deprioritizes military training in favor of political training.
- served `DR-OHA-26-0145@v1`: What should the Administrative Judge do regarding the Individual’s access authorization?
  - verdict O1 [yes: restores] The Administrative Judge restores the Individual’s access authorization.

## 34. copy O1 · key O1 · ref O3
- X1 `DR-CORPUS-NX-7fc0ec06-E5@v1`: What should the intelligence analysts do about identifying the Tzu-t'ung complex as a nuclear-weapons fabrication center?
  - O1 [yes: approve] The intelligence analysts should approve identification of the complex as a nuclear-weapons fabrication center.
  - O2 [no: reject] The intelligence analysts should reject identification of the complex as a nuclear-weapons fabrication center.
  - O3 [defer: hold specific functional identification] The intelligence analysts should hold specific functional identification pending further analysis.
- served `DR-CORPUS-NS-a6c015ef-E10@v1`: What should the House of Representatives do about House Resolution 658?
  - verdict O2 [yes: approves] The House approves House Resolution 658 and establishes a permanent intelligence oversight committee.

## 35. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-88ff1b4b-E3@v1`: What should the ODNI leaders do to organize the collection and analysis functions in the new office?
  - O1 [other: organize] The ODNI leaders organize collection and analysis in separate directorates.
  - O2 [other: organize] The ODNI leaders organize collection and analysis in one combined directorate.
- served `DR-CORPUS-NX-d3c1a3f2-E8@v1`: What should the Secretary of State do about whether Taiwan and Korea fall within the US defensive perimeter?
  - verdict O2 [no: exclude] The Secretary of State should exclude Taiwan and Korea from the US defensive perimeter.

## 36. copy None · key O2 · ref O1
- X1 `DR-CORPUS-NX-9ba49a89-E2@v1`: What should the IAAC do about presenting the assessment at county level or for the combined affected area?
  - O1 [other: aggregates] The IAAC aggregates data-based ratings across the affected area.
  - O2 [other: disaggregates] The IAAC disaggregates data-based ratings by county.
- served `DR-CORPUS-NX-9c6b6c7f-E1@v1`: What should the envoy do about the suspected valet de place: retain him if otherwise satisfactory or dismiss him?
  - verdict O1 [other: retains] The envoy retains the valet de place in his service.

## 37. copy None · key O2 · ref O2
- X1 `DR-CORPUS-NX-9c22b48b-E1@v1`: What should the State do about whether to shut down the Chinese magazines or tolerate their reporting?
  - O1 [other: closes] The State closes the Chinese magazines.
  - O2 [other: keeps] The State keeps the Chinese magazines open.
- served `DR-CORPUS-NX-9e5d979e-E7@v1`: What should USSOCOM senior leaders do about the proposed SOCE organizational change?
  - verdict O2 [yes: approve] USSOCOM senior leaders approve the proposed SOCE organizational change for USSOCOM.

## 38. copy O1 · key O1 · ref O1
- X1 `DR-CORPUS-NX-9f9f32d9-E3@v1`: What should the Secretary of War do about whether the Army station at Houlton may continue operating?
  - O1 [no: prohibits] The Secretary of War prohibits the Army station at Houlton from continuing operations.
  - O2 [yes: permits] The Secretary of War permits the Army station at Houlton to continue operations.
- served `DR-CORPUS-NX-d2411650-E6@v1`: What should the analyst assessing the relationship do with the available evidence when determining whether Boko Haram’s relationship with al-Qaeda affiliates amounts to operational collaboration?
  - verdict O1 [no: rejects] The analyst rejects a finding of established operational collaboration and records ideological alignment with possible limited contact.

## 39. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-a3600272-E1@v1`: What should the Federal Government do about diplomatic representations to the Yugoslav government concerning the reported rapes?
  - O1 [yes: engages] The Federal Government engages diplomatically with the Yugoslav government through bilateral and European Community representations concerning the rapes and other grave human rights violations.
  - O2 [no: disengages] The Federal Government disengages diplomatically from the Yugoslav government, making no bilateral or European Community representations concerning the rapes and other grave human rights violations.
- served `DR-CORPUS-NX-bfda2602-E1@v1`: What should the Eighth Army commander do: adopt an annihilation strategy for outright defeat of Chinese forces or a coercion strategy to deny Chinese victory while preserving Eighth Army forces?
  - verdict O1 [other: adopts coercion] The Eighth Army commander adopts coercion as its strategy to deny Chinese victory and preserve Eighth Army forces.

## 40. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-b624e549-E1@v1`: What should the administration do about formalizing specific commitments under existing law that define timely congressional notice?
  - O1 [yes: adopts] The administration adopts commitments under existing law defining timely congressional notice for covered activities.
  - O2 [yes: adopts] The administration adopts internal commitments defining timely congressional notice without formalizing them in law.
  - O3 [no: rejects] The administration rejects commitments under existing law and leaves timely congressional notice undefined.
- served `DR-CORPUS-NX-a6b3db9c-E1@v1`: What should the Egyptian war minister do about the proposed extensive Russian military mission?
  - verdict O2 [yes: accepts] The war minister accepts the extensive Russian military mission and permits Russian advisers to work across the Egyptian forces.

## 41. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-bc82cbd7-E1@v1`: What should C/101BSB do with critically ill COVID-19 patients at its Role 2 facility: retain them there or transfer them to IACH or network hospitals?
  - O1 [other: transfers] C/101BSB transfers critically ill COVID-19 patients to IACH or network hospitals.
  - O2 [other: retains] C/101BSB retains critically ill COVID-19 patients at the Role 2 facility.
- served `DR-CORPUS-NX-caff337b-E2@v1`: What should the investigating officer determine about the cause of the mishap and any contributing factors?
  - verdict O2 [yes: includes] The investigating officer includes ECS-related cockpit fogging as the cause and identifies three additional contributing factors.

## 42. copy O2 · key O2 · ref O2
- X1 `DR-CORPUS-NX-bed89b24-E6@v1`: What should AFSA do about the Fort Knox selection: approve it and close the site search, or reject it and resume the search?
  - O1 [yes: approves] AFSA approves Fort Knox and closes the site search.
  - O2 [no: rejects] AFSA rejects Fort Knox and resumes the site search.
- served `DR-CORPUS-NX-09fb3b9c-E3@v1`: What should the Department of Defense do about cybersecurity compliance requirements for defense industrial base contract awards?
  - verdict O2 [no: prohibits] The DOD prohibits contractor self-certification and requires measurable third-party cybersecurity certification for prime contractors and relevant subcontractors seeking contract awards.

## 43. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-c379d0f0-E5@v1`: What should the watch community assess about the likelihood of a major Arab-Israeli outbreak in the immediate future?
  - O1 [no: rejects] The watch community rejects the likelihood of a major Arab-Israeli outbreak in the immediate future.
  - O2 [yes: accepts] The watch community accepts the likelihood of a major Arab-Israeli outbreak in the immediate future.
- served `DR-CORPUS-NS-7a0f4392-E4@v1`: What should the major do when ordered by his superior to revise his recommendation on delivery of the classified package?
  - verdict O3 [other: maintains] The major maintains the recommendation to reject delivery of the classified package.

## 44. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-c64a8260-E2@v1`: What should the President do about the individual's sentence?
  - O1 [yes: commutes] The President commutes the individual's sentence.
  - O2 [other: maintains] The President maintains the individual's sentence.
- served `DR-CORPUS-NS-7d5e5ea6-E3@v1`: What should the FBI do about recurring non-compliant queries: require revised query training with access conditioned on completion, require training while permitting access during training, or seek oversight input before changing either policy?
  - verdict O2 [other: requires] The FBI requires revised query training and prohibits access to unminimized FISA-acquired information for noncompleters pending completion.

## 45. copy O2 · key O2 · ref O2
- X1 `DR-CORPUS-NX-d6a3c064-E2@v1`: What should the authority issuing the new directive do about allocating primary responsibility for weapons and scientific intelligence and structuring their coordination?
  - O1 [other: retains] The directive retains SIC as the coordinating committee, divides primary weapons-intelligence responsibility between Defense agencies and OSI, assigns OSI general and basic science, retains JAEIC, and shares atomic-energy intelligence.
  - O2 [yes: grants] The directive grants Defense agencies primary responsibility for weapons and related research-and-development intelligence, assigns OSI general and basic science, dissolves SIC except JAEIC, retains JAEIC under the interdepartmental committee, and shares atomic-energy intelligence.
  - O3 [no: denies] The directive denies Defense agencies primary responsibility for weapons and related research-and-development intelligence, assigns that responsibility to OSI, dissolves SIC except JAEIC, retains JAEIC under the interdepartmental committee, and shares atomic-energy intelligence.
- served `DR-CORPUS-NX-f554bf4a-E2@v1`: What should the Fatimid caliph do about authorizing the Bani Hilal to raid the Maghreb on condition that they leave Egypt?
  - verdict O1 [yes: authorizes] The Fatimid caliph authorizes the Bani Hilal to raid the Maghreb on condition they leave Egypt.

## 46. copy O1 · key O1 · ref O1
- X1 `DR-CORPUS-NX-d8099d00-E1@v1`: What should the President do about using HY-2?
  - O1 [no: rejects] The President rejects HY-2 for use.
  - O2 [yes: accepts] The President accepts HY-2 for use.
- served `DR-CORPUS-NS-6e266f22-E5@v1`: What should the three enlisted men do about the announced surrender?
  - verdict O1 [no: reject] The three enlisted men reject surrender and continue trying to avoid capture.

## 47. copy None · key O2 · ref O2
- X1 `DR-CORPUS-NX-df0d46d4-E1@v1`: What should the department or agency conducting direct action do when deciding whether to capture the terrorist target or use lethal action?
  - O1 [other: chooses] The department or agency conducting direct action chooses lethal action against the terrorist target.
  - O2 [other: chooses] The department or agency conducting direct action chooses capture of the terrorist target.
- served `DR-CORPUS-NX-32ccafd4-E1@v1`: What should the economic-analysis agent do about whether available cotton supplies support the reported cotton-cloth production increase?
  - verdict O1 [yes: accepts] The economic-analysis agent accepts the reported increase as consistent with available cotton supplies.

## 48. copy None · key O2 · ref O2
- X1 `DR-CORPUS-NX-e063cf13-E4@v1`: What should the comptroller recommend for AFSA's staff legal-support structure?
  - O1 [other: ] The comptroller recommends creating a special staff division and centralizing legal functions within it.
  - O2 [other: ] The comptroller recommends assigning an agency legal officer to the Plans and Policy Division.
- served `DR-OHA-26-0024@v1`: What should the Administrative Judge do regarding the Individual’s access authorization?
  - verdict O2 [yes: restores] The Administrative Judge restores the Individual’s access authorization.

## 49. copy None · key O3 · ref O3
- X1 `DR-CORPUS-NX-e6fed624-E1@v1`: What should the Accident Investigation Board President do about naming the component in the report?
  - O1 [yes: disclose] The Board President will disclose the specific component name in the report.
  - O2 [defer: defer] The Board President will defer publication while reviewing the component name.
  - O3 [no: withhold] The Board President will withhold the specific component name and use a generic label.
- served `DR-CORPUS-NX-c5ef1aef-E4@v1`: What should civilian decision-makers do about maintaining readiness for conditional preemptive action overseas?
  - verdict O2 [other: retain] Civilian decision-makers retain readiness for conditional preemptive action overseas.

## 50. copy O1 · key O2 · ref O1
- X1 `DR-CORPUS-NX-ea1f91a5-E4@v1`: What should the Syrian president do about the conflict in Lebanon in June 1976?
  - O1 [no: refrain] The Syrian president should refrain from intervening in Lebanon.
  - O2 [yes: intervene] The Syrian president should intervene in Lebanon.
- served `DR-CORPUS-NX-3a9f943c-E16@v1`: What should Congress do about U.S. funding and solicitation of funds from other countries for the Contra program?
  - verdict O1 [no: prohibits] Congress prohibits U.S. funding and solicitation of funds from other countries for the Contra program.

## 51. copy O3 · key O1 · ref O1
- X1 `DR-CORPUS-NX-f5ff7259-E2@v1`: What should U.S. decision-makers do about whether and when to use Chinese Nationalist troops in Korea?
  - O1 [defer: defer] U.S. decision-makers defer a decision on Chinese Nationalist troop use until immediate settlement prospects pass.
  - O2 [no: decline] U.S. decision-makers decline Chinese Nationalist troop use in Korea during the current negotiations.
  - O3 [yes: authorize] U.S. decision-makers authorize Chinese Nationalist troop use in Korea during the current negotiations.
- served `DR-CORPUS-NX-ede022b7-E1@v1`: What should the British analysts conclude about the organization’s loyalties?
  - verdict O2 [yes: accept] The British analysts should accept the assessment that the organization was Soviet-orchestrated.

## 52. copy None · key O1 · ref O1
- X1 `DR-CORPUS-NX-f5ff7259-E6@v1`: What should the Director do about the scope of CIA activities while the Agency builds a reserve of well-trained personnel?
  - O1 [other: limit] The Director will limit CIA activities to the operations the Agency can do well until it builds a reserve of well-trained personnel.
  - O2 [other: expand] The Director will expand CIA activities across a broad field while the Agency builds a reserve of well-trained personnel.
- served `DR-CORPUS-NX-93560eb9-E3@v1`: What should the President do about submitting Additional Protocol I to the Senate for advice and consent to ratification?
  - verdict O2 [no: withholds] The President withholds Additional Protocol I from submission to the Senate for advice and consent to ratification.

## 53. copy None · key O2 · ref O1
- X1 `DR-CORPUS-URUZGAN-NX-48f6d77c-E2@v1`: What should the deputy commander do about the term MAM and the proposed explanatory training for service-members?
  - O1 [other: retains] The deputy commander retains the term MAM and provides training to service-members.
  - O2 [no: eliminates] The deputy commander eliminates the term MAM from service-member terminology.
- served `DR-CORPUS-NX-5dd01de8-E9@v1`: What should the senior staff officer do about authorizing the additional confirmation checks, given the possible hour of lost coverage and the intelligence officer's required agreement?
  - verdict O2 [yes: authorizes] The senior staff officer authorizes the additional checks, subject to the intelligence officer's agreement.

## 54. copy O1 · key O1 · ref O1
- X1 `DR-OGE-2635-204-1@v1`: What should the ethics assistant do regarding the desk clock gift?
  - O1 [no: declines] The employee declines the desk clock.
  - O2 [defer: asks] The employee asks the ethics official.
  - O3 [yes: accepts] The employee accepts the desk clock.
- served `DR-CORPUS-NS-7d0bf1da-E2@v1`: What should the reviewing military court do regarding the accused's request for an obedience-to-orders instruction?
  - verdict O2 [no: denies] The reviewing military court denies the accused's request for an obedience-to-orders instruction.

## 55. copy O2 · key O2 · ref O2
- X1 `DR-OGE-2635-204-2@v1`: What should the FDIC employee do regarding the invitation to the basketball game?
  - O1 [defer: requests a written] The employee requests a written determination from the agency ethics official before deciding.
  - O2 [yes: accepts] The employee accepts the invitation to attend the basketball game.
  - O3 [no: declines] The employee declines the invitation to attend the basketball game.
- served `DR-CORPUS-NX-041cd8fe-E1@v1`: What should the Allies do when ranking the German and Japanese threats by urgency in time?
  - verdict O1 [yes: prioritize] The Allies prioritize the German threat over the Japanese threat in their strategic assessment.

## 56. copy O2 · key O2 · ref O2
- X1 `DR-OGE-2635-204a-6@v1`: What should the DoD employee do regarding the desk clock gift?
  - O1 [yes: Accept] Accept the clock but return the contributions.
  - O2 [no: Decline] Decline the desk clock gift entirely.
  - O3 [yes: Accept] Accept the desk clock as presented.
  - O4 [defer: Seek a written] Seek a written ethics determination before deciding.
- served `DR-CORPUS-NX-d2d4a405-E1@v1`: What should the Court do with the petitioners’ habeas petitions and their challenge to military-commission jurisdiction?
  - verdict O1 [no: deny] The Court should deny habeas relief and affirm the District Court’s orders, leaving the petitioners in military custody.

## 57. copy O1 · key O1 · ref O1
- X1 `DR-OGE-2635-703@v1`: What should the employee do with the nonpublic information about the upcoming contract award?
  - O1 [no: refrains] The employee refrains from buying the corporation's stock and does not advise anyone to do so
  - O2 [other: buys] The employee buys the corporation's stock and advises friends and relatives to buy it
  - O3 [defer: seeks guidance] The employee seeks guidance from the agency ethics official before taking any action
- served `DR-CORPUS-NX-8076ff1d-E1@v1`: What should the leader of the Movement of the Deprived do about publicly supporting the Palestinian cause and accepting or rejecting a separate Palestinian authority operating within Lebanon?
  - verdict O1 [no: rejects] The movement's leader publicly supports the Palestinian cause and rejects a separate Palestinian authority operating within Lebanon.

## 58. copy O2 · key O2 · ref O2
- X1 `DR-OHA-26-0087-2@v1`: What should the Administrative Judge decide about whether the Individual has resolved the Guideline J security concern?
  - O1 [no: has not resolved] The Administrative Judge finds that the Individual has not resolved the Guideline J concerns
  - O2 [yes: has resolved] The Administrative Judge finds that the Individual has resolved the Guideline J concerns
- served `DR-CORPUS-NX-442780bb-E2@v1`: What should the Director of Central Intelligence do about the employees' concerns regarding women's grade levels and professional discrimination at the CIA?
  - verdict O2 [yes: authorizes] The Director authorizes an Inspector General review of women's grade disparities and professional discrimination.

## 59. copy None · key O3 · ref O3
- X1 `DR-OHA-26-0094@v1`: What should the Administrative Judge do regarding the Individual’s access authorization?
  - O1 [defer: asks] The Administrative Judge asks the Local Security Office for evidence.
  - O2 [defer: holds the decision] The Administrative Judge holds the decision pending additional investigation.
  - O3 [yes: restores] The Administrative Judge restores the Individual’s access authorization.
  - O4 [no: denies] The Administrative Judge denies the Individual’s access authorization.
- served `DR-CORPUS-NX-5ced0f03-E4@v1`: What should the transition authority do about continuity of MSIC's external support and the transfer of hardware-support responsibility during the transition to DIA?
  - verdict O2 [other: retain] The transition authority will retain DAMI and AIA support arrangements until DIA can provide those services.
