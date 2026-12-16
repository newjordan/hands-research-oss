# Handoff — iteration31: passive-return calibration obstruction and release branch

## Mandatory status

Actual H3/Comfy perfect timing/execution **NOT_ESTABLISHED**. No audio/video/Blender/Comfy output generated or promoted; no global acceptance command bound. No production fix installed. The intended continuous hybrid solver was not rushed past a newly identified return-law calibration obstruction.

## Completed work / final canonical

```sh
bash results/skeleton_piano/review_20261021_passive31/canonical_check.sh
```

Final actual EXIT0 retained in `canonical.log` and `canonical.exit`. **6 focused optimized-Python tests;39 actual calls freshly computed by the final invocation;395,222 verifier predicates;446/446 prior receipt entries unchanged,438 distinct paths.** Prior set=421 entries16–29 plus25 audit30. Predicate count is not independent trials or output accuracy. No new full-package suite claimed.

Report `reports/research-671292e2416696ee8cfe959cdcc8ad4f-31.md` (~15KB). Evidence `results/skeleton_piano/review_20261021_passive31/`: final measured.json (~68MB), bounded summary_compact.json49,085bytes, experiment.py, verify_checkpoint.py, canonical_check.sh, checkpoint, source_snapshot/target_bindings, focused/measurement/canonical logs, sealed receipt. Earlier attempts kept separately. Named manifest31 publishes explicit report/summary/checkpoint/handoff as worker `reported` only; host saved-receipt sync/deposit/admission NOT_CLAIMED.

## New target sources

- `/home/frosty40/h3b_pkg/h3_tools/piano_passive_load.py` SHA868a543c22fec049bebb1b5e2d647e281baca7fc5dd24b5f89b2b2b574fba636
- `/home/frosty40/h3b_pkg/tests/test_piano_passive_load.py` SHAed71a95797e6daf160ebbba19dfb619cdd1e16d27c527f08ae8aad1f73ca6e1e

PassiveLoad conditional diagnostic, not dynamic solver/replacement. None on_mass is explicitly quasi_static_not_identifiable, not zero mass. Independent rational arithmetic;96 reconstruction combinations; positive admissible and boundary controls; fail-closed bad inputs. Reviewer checked algebra/tests, requested sign convention clarification and explicit .3493 assertion, both incorporated. Not output/physical acceptance.

Production action unchanged c100649742b4c7852f7f85f8323fdad5ce96a91d05af7764500f5a0cf2499399. All published historical source/receipt files unchanged.

## Finding1 — conditional calibration obstruction

Under constant symmetric Coulomb friction, constant lever ratio R, M_on=M_key+R²*m_h, SAME ideal point hammer accelerates g, and NO extra return spring/changing friction:

W=(DW+UW)/2; C=(DW−UW)/2; Q=(M_on−M_key)*g/R.

Free UW=UW−Q. Nominals DW.49,UW.245,M_on.2,M_key.05,R5,g9.81 give Q.2943N,W.3675,C.1225,free key weight.0732,free DW.1957,**free UW−.0493N**. Negative signed upward acceleration−.986m/s² decelerates an already-rising key, NOT spontaneous down motion from rest. Cannot spontaneously return under these conditional assumptions. 6m/s² needs.3N; conditional extra upward force **.3493N**. Even zero hammer mass maxUW/Mkey=4.9<6. Spontaneous onmass strict bound.174872579kg; effective hammerg strict bound8.166666667 at.2. Model's6m/s² onmass bound.02196738<keymass.05=>empty admissible set. Positive control onmass.1,requested2 is admissible.

IMPORTANT: real rotational inertia doesn't identify gravitational torque. Production empirical A_RETURN could be intentional. This is NOT proof that real piano or production return is physically wrong. It blocks calling the proposed point-hammer masses/DW a calibrated passive full-cycle model. Need explicit empirical return law or measured spring/friction/lever geometry.

## Finding2 — actual one-step roundoff-triggered release delay

Final39calls=16 initialized base(2mass×4rates1/4/16/64kHz×2phases0/.37)+8 fullhistorybase(2mass×1/64kHz×2phases)+8 chunkcontrols(.007vs.02s)+7 depth-sign controls. One fixed pad pitch60 source17 leverage1, geometry mocked, globals restored finally, no inverseforce or feedback.

Initialized key.008m demand.008+DW/K_PAD held until.02s thenremoved. Hammer starts **PARKED state2**, notonjack orairborne. No blows. Finitemass pre-release speed+3.5527e−16m/s atphase0. `dn=(F>DW)|(v>0)` takes down branch on first contact-free step, clampsv0, doesn'tmove. Returnstartsnextstep. None branch exactv0returnsimmediately. Paired delaysexact1step:1msat1kHz;15.625usat64kHz. Phase0reset/down/top:None1k.046/.059/.072s;mass1k.047/.060/.073. None64k.0458125/.058734375/.071640625;mass64k.045828125/.05875/.07165625. All endpoints, not legacy startlabels. No sounding initializednote=>NOTaudioofferror. Scalesdt, unlike24impulseresidual.

Depthcontrols1k: .0065/.007/.0075/.0078exactv0immediatereturn;.0079/.0081/.0084tinypositivevdelay1. No arbitrary epsilon installed.

Initialized recurrence u=u0−3dt²*j(j+1),v=−6dt*j,j=nordelayedn−1. Maxresidualbase3.122e−13m/2.419e−11m/s. Fullpressinput−.001until.01then.25m/sto.00649removed.045. Startskey0,uninterruptedhistory;each12callsinclchunksoneblowNOTscoreacceptance. Eightchunkcontrols exactsamehistory/blows. Offjackno-contactnegativevreturnpairs all6m/s²±3e−8.

CRITICAL force caveat: mass-enabled actual return pairs are PARKEDstate2, can exchange repetition-lever reaction. **No finite-mass airborne-return pairs obtained**, including12additionalexplorations. Final measured extra-force-residual fields NULL;parked_force_balance_certified:false. .3493N is CONDITIONAL algebra, NOT measured isolated production force deficit. Quasistatic fullhistories haveairbornepairsbutcannotidentifyfiniteforce. Early parked-force interpretation kept under measured_parked_force_interpretation/provisionalcheckpoint, excluded final. Initial recurrence and first fullhistory damper-query errors preserved/disclosed. Final damper query usesactualtrue-to-falsecrossings.

## Next necessary work

1. Declare/calibrate offjack return, friction, repetition-lever/return spring forces. Or explicitly use empirical hybridreturn; never silently blendpassiveclaimwithA_RETURN. Needmassflightreturnfixture ifclaimingisolatedforcebalance.
2. Resolve release at sharedcontinuousclock without roundoffv>0 fullstephold, alongsidecatch/disarm/impact/damper/reset/ties. Preserve26positivecontrol and24momentum/loadsemantics; bothmodes/history/repetition. No guard/reorderpromotion.
3. Thenfixedrealcontactowner/onset/release/velocity replay, safearticulatedgeometry, actualH3/Comfypixels+sound independentacceptance. Halfdepthnotphysicalstrike,diagnosticgreenisnotmusicalperfection.

Do not edit prior published reports/receipts/evidence. Fresh versioned paths for changes; old source-bound canonical gates can need exact historical archives. Checkpoint is create-only; canonical may reproduce identical bytes. No broad overlapping benchmark needed.
