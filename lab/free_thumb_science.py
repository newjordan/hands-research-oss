"""Pin read primary literature and the distinct task-domain limitations."""
import json,sys
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from lab.free_thumb_transfer import FOLDER
class Text(HTMLParser):
    def __init__(self):super().__init__();self.parts=[]
    def handle_data(self,s):self.parts.append(s)
def main():
    source=ROOT/'lab/references/hand_style_20261012/Furuya2011_PMC3234081.html'
    p=Text();p.feed(source.read_text());t=' '.join(p.parts)
    snippets=[]
    for begin,end in [('Abstract','METHODS'),('Subjects.','The pianists played a digital piano')]:
        i=t.find(begin);j=t.find(end,i+len(begin))
        if i<0 or j<0:raise ValueError('Primary excerpt boundaries missing')
        snippets.append(dict(begin=begin,end=end,text=t[i:j]))
    folder=ROOT/'lab/references/free_thumb_transfer_20261014';folder.mkdir(exist_ok=True)
    publish(folder/'PRIMARY_EXCERPTS.json',dict(status='reported',citation='Furuya, Flanders & Soechting (2011), Hand kinematics of piano playing, J Neurophysiol 106:2849–2864',doi='10.1152/jn.00378.2011',url='https://pmc.ncbi.nlm.nih.gov/articles/PMC3234081/',source=str(source.relative_to(ROOT)),source_sha256=sha(source),excerpt_sha256=None,excerpts=snippets,interpretation='Task-dependent thumb coordination motivates testing in the actual passage rather than a generic rest-pose transplant. Five expert subjects/right-hand sixteenth-note single-note passages with no chords do NOT validate our left-hand held-bass posture, clinical bounds, wrist angles, or optimizer offsets. Naturalness is not inferred from crossing counts.'))
    print('PRIMARY_PIANO_SCIENCE_PINNED')
if __name__=='__main__':main()
