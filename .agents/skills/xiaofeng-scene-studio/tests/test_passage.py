"""No Blender required. Distinguish a narrow gap from an off-center line."""
from pathlib import Path
import sys, unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"references/scene-reconstruction/scripts"))
from level_scene import Hit
from traversal_check import check


class Hall:
    def __init__(self,left,right):
        self.edges=(left,right)
    def cast(self,group,p,d,reach):
        x,y,z=p
        if group=="ground":
            return Hit((x,y,0),(0,0,1),"floor",z)
        if not d[0]:
            return None
        side=0 if d[0]<0 else 1
        wall=self.edges[side]
        if wall is None:
            return None
        if z>.2:
            wall+=.2*d[0]
        dist=abs(wall-x)
        if dist<=reach:
            return Hit((wall,y,z),(1,0,0),("west","east")[side],dist)


class Passage(unittest.TestCase):
    def route(self,left,right,**more):
        limits=dict(radius=.3,height=1.8,step=.22,slope_deg=45,spacing=.1)
        return check(Hall(left,right),dict(routes={"exit":[[0,0],[0,1]]},z_range=[-1,3],
                         traversal={**limits,**more}))["routes"]["exit"]
    def test_separate_width_and_center(self):
        r=self.route(-.31,.258)
        section=r["narrowest"]
        self.assertAlmostEqual(section["width"],.568)
        self.assertAlmostEqual(section["width_margin"],-.032)
        self.assertEqual(section["classification"],"narrow")
        self.assertEqual(section["left"]["object"],"west")
        r=self.route(-.52,.26)
        self.assertEqual(r["narrowest"]["classification"],"off_center")
        self.assertEqual(r["status"],"flagged")
        self.assertEqual(self.route(-.45,.45)["narrowest"]["classification"],"fits_section")

    def test_no_fake_width(self):
        r=self.route(-.23,None)
        self.assertIsNone(r["narrowest"])
        self.assertEqual(r["status"],"flagged")
        self.assertEqual(r["two_sided_samples"],0)
        self.assertIsNone(self.route(-2,2)["narrowest"])
        self.assertAlmostEqual(self.route(-2,2,section_reach=3)["narrowest"]["width"],4)
        for x in (0,.2,True,float("nan")):
            with self.assertRaises(ValueError):
                self.route(-.4,.4,section_reach=x)

    def test_distinct_world_positions(self):
        from pinhole import Camera,project_landmarks
        shots={"a":Camera(800,600,400,0)}
        r=project_landmarks(shots,{"root":(0,1,0),"window":(0,1,0),"aft":(0,3,0)})
        self.assertEqual(r["a"]["root"]["same_position"],["window"])
        self.assertNotIn("same_position",r["a"]["aft"])
        self.assertEqual(r["a"]["window"]["same_position"],["root"])

class Passage27(unittest.TestCase):
    def test_blocker_and_gap_both_survive(self):
        class Broken(Hall):
            def cast(self,group,p,d,reach):
                if group=='ground' and p[1]<.2:
                    return None
                return super().cast(group,p,d,reach)
        cfg=dict(z_range=[-1,1],traversal=dict(radius=.3,height=1.8,step=.22,slope_deg=45,spacing=.05),
                 routes={'cross':[[0,0],[0,1]],'wide':[[2,.4],[2,1]]})
        r=check(Broken(-.2,.2),cfg)['routes']['cross']
        self.assertEqual(r['status'],'flagged')
        self.assertTrue(r['coverage_incomplete'])
        self.assertIn('obstacle',r['hazards'])
        self.assertGreater(r['unresolved']['no_ground'],0)
        self.assertEqual(check(Broken(None,None),cfg)['routes']['cross']['status'],'unknown')
