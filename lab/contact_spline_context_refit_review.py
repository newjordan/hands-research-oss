"""New actual render of the physically refitted smooth context, not failed v1."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab import contact_spline_context_review as review
from lab.contact_spline_context_refit import OUT
from lab.native_joint_path_trial import publish
from lab.contact_spline_trial import FOLDER_OUT


def main():
    result=json.loads((OUT/'MATCHED_MOTION.json').read_text())
    if not result['local_all_components_clear']:
        raise ValueError('No all-component local motion/contact gain; refit remains unaccepted')
    old=FOLDER_OUT/'constrained0.PATH.json'
    # Reuse the rendering implementation, explicitly selecting the NEW root/arm
    # context and new contact-constrained joint evaluator. Never overwrite v1.
    review.OUT=OUT
    review_path=OUT/'PATH.json'
    import shutil
    # The review helper selects its joint descriptor from FOLDER_OUT. Keep a
    # private input view rather than swapping an earlier immutable descriptor.
    view=OUT/'render_inputs';view.mkdir(exist_ok=True)
    publish(view/'constrained0.PATH.json',json.loads(review_path.read_text()))
    review.FOLDER_OUT=view
    baseline=json.loads((FOLDER_OUT/'MATCHED_MOTION.json').read_text())
    publish(view/'MATCHED_MOTION.json',baseline)
    motion=result['matched_grid_motion']['context_refit']['material_grid_mm']
    publish(OUT/'MATERIAL_MOTION.json',dict(status='reported',native_context_exact=True,
        whole_skin=motion['all'],distal_bass=motion['distal_bass'],performance_accepted=False))
    review.main()


if __name__=='__main__':main()
