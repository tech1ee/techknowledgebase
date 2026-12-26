"""Endpoint-cell membership, depth and exhaustive feasible-subset references."""
import itertools as it
import unittest
from interval_models import *

SPANS=tuple((a,b)for a in (-1,0,1,2)for b in (-1,0,1,2)if a<=b)
PROBES=range(-3,6)  # Twice the real coordinate: endpoints AND between-endpoint cells.

def collections(maximum=3,spans=SPANS):
    return (rows for n in range(maximum+1)for rows in it.product(spans,repeat=n))

def membership(rows,p,closed=True):
    return any(2*a<=p<=2*b if closed else 2*a<=p<2*b for a,b in rows)

def depth(rows,closed=False):
    return max((sum(2*a<=p<=2*b if closed else 2*a<=p<2*b for a,b in rows)for p in PROBES),default=0)

def canonical_sets():
    return sorted({tuple(map(tuple,merge_closed(rows)))for rows in collections()})


def best_activity_count(rows):
    return max((len(chosen)for n in range(len(rows)+1)for chosen in it.combinations(range(len(rows)),n)
                if all(not overlaps(rows[a],rows[b],closed=False)for a,b in it.combinations(chosen,2))),default=0)


class IntervalTests(unittest.TestCase):
    def test_01_closed_contact_and_point(self):
        self.assertTrue(overlaps([1,2],[2,3]));self.assertTrue(overlaps([2,2],[2,2]))
        self.assertFalse(overlaps([1,2],[3,4]))

    def test_02_half_open_contact_and_empty(self):
        self.assertFalse(overlaps([1,2],[2,3],closed=False))
        self.assertFalse(overlaps([2,2],[1,3],closed=False))
        self.assertTrue(overlaps([1,3],[2,4],closed=False))

    def test_03_closed_union_cell_membership(self):
        for rows in collections(4):
            result=merge_closed(rows)
            check_rows(result,canonical=True)
            for p in PROBES:self.assertEqual(membership(result,p),membership(rows,p))

    def test_04_running_maximum_not_raw_previous(self):
        self.assertEqual(merge_closed([[1,10],[2,3],[4,5]]),[[1,10]])
        self.assertFalse(overlaps([2,3],[4,5]));self.assertTrue(overlaps([1,10],[4,5]))

    def test_05_unsorted_gap_counterexample(self):
        self.assertEqual(merge_closed([[3,5],[1,2],[6,8]]),[[1,2],[3,5],[6,8]])
        self.assertEqual(merge_closed([[1,4],[0,2],[3,5]]),[[0,5]])

    def test_06_readonly_merge_and_owned_output(self):
        rows=[[3,5],[1,4],[8,9]];before=[r[:]for r in rows];result=merge_closed(rows)
        self.assertEqual(rows,before);result[0][1]=99;result[-1][0]=-99;self.assertEqual(rows,before)

    def test_07_explicit_inplace_mutation_and_alias(self):
        rows=[[3,5],[1,4]];result=merge_in_place_owned(rows)
        self.assertEqual(rows,[[1,5],[3,5]]);self.assertIs(result[0],rows[0])
        result[0][1]=99;self.assertEqual(rows[0][1],99)

    def test_08_preflight_before_owned_writes(self):
        for rows in ([[3,5],[2,1]],[[3,5],[1]],[[3,5],[False,7]]):
            before=[r[:]for r in rows]
            with self.assertRaises((ValueError,TypeError)):merge_in_place_owned(rows)
            self.assertEqual(rows,before)
        with self.assertRaises(TypeError):merge_in_place_owned(((1,2),))

    def test_09_empty_closed_extremes_and_measure(self):
        self.assertEqual(merge_closed([]),[])
        self.assertEqual(merge_closed([[-2**31,2**31-1],[0,0]]),[[-2**31,2**31-1]])
        self.assertEqual(covered_length([[-2**31,2**31-1]]),2**32-1)
        self.assertEqual(covered_length([[2,2]]),0);self.assertTrue(membership([[2,2]],4))

    def test_10_half_open_union_touch_policies(self):
        for rows in collections():
            for coalesce in (False,True):
                result=merge_half_open(rows,coalesce_touch=coalesce)
                for p in PROBES:self.assertEqual(membership(result,p,False),membership(rows,p,False))
        self.assertEqual(merge_half_open([[1,2],[2,3]]),[[1,3]])
        self.assertEqual(merge_half_open([[1,2],[2,3]],coalesce_touch=False),[[1,2],[2,3]])

    def test_11_insert_cell_membership_all_small(self):
        for rows in collections():
            canonical=merge_closed(rows)
            for added in SPANS:
                result=insert_closed(canonical,added);check_rows(result,canonical=True)
                for p in PROBES:self.assertEqual(membership(result,p),membership([*canonical,added],p))

    def test_12_insert_requires_canonical_input(self):
        for rows in ([[2,3],[0,1]],[[0,2],[1,3]],[[0,1],[1,2]]):
            with self.assertRaises(ValueError):insert_closed(rows,[5,6])
        with self.assertRaises(ValueError):insert_closed([],[2,1])

    def test_13_insert_three_phases_and_ownership(self):
        rows=[[1,2],[3,5],[6,7],[8,10],[12,16]];added=[4,8];before=[r[:]for r in rows]
        result=insert_closed(rows,added);self.assertEqual(result,[[1,2],[3,10],[12,16]])
        result[0][0]=99;result[1][1]=99;result[-1][1]=99
        self.assertEqual(rows,before);self.assertEqual(added,[4,8])
        self.assertEqual(insert_closed([],[-1,-1]),[[-1,-1]])

    def test_14_intersection_independent_cells(self):
        for a,b in it.product(canonical_sets(),repeat=2):
            result=intervalIntersection(a,b);check_rows(result,canonical=True)
            for p in PROBES:self.assertEqual(membership(result,p),membership(a,p)and membership(b,p))

    def test_15_intersection_output_not_minimum_input_length(self):
        a=[[0,100]];b=[[i,i+1]for i in range(1,20,2)]
        result=intervalIntersection(a,b);self.assertEqual(result,b);self.assertGreater(len(result),min(len(a),len(b)))
        self.assertLessEqual(len(result),len(a)+len(b)-1)

    def test_16_closed_point_intersection_and_canonical_guards(self):
        self.assertEqual(intervalIntersection([[0,2],[5,10],[13,23]],[[1,5],[8,12],[15,24]]),[[1,2],[5,5],[8,10],[15,23]])
        with self.assertRaises(ValueError):intervalIntersection([[0,2],[1,3]],[[0,4]])
        self.assertEqual(intervalIntersection([],[[1,2]]),[])

    def test_17_allocated_rooms_against_independent_depth(self):
        for rows in collections(4):
            self.assertEqual(minMeetingRooms(rows),depth(rows))
            self.assertEqual(allocate_rooms(rows,closed=True)[0],depth(rows,True))

    def test_18_room_assignments_form_compatible_chains(self):
        for rows in collections():
            count,ids=allocate_rooms(rows)
            self.assertEqual(len(ids),len(rows))
            for i,row in enumerate(rows):
                if row[0]==row[1]:self.assertEqual(ids[i],-1)
                else:self.assertTrue(0<=ids[i]<count)
            for i,j in it.combinations(range(len(rows)),2):
                if ids[i]>=0 and ids[i]==ids[j]:self.assertFalse(overlaps(rows[i],rows[j],closed=False))

    def test_19_allocated_is_not_currently_active(self):
        rows=[[0,10],[1,2],[11,12]]
        self.assertEqual(minMeetingRooms(rows),2);self.assertEqual(active_rooms(rows),2)
        self.assertEqual(sum(a<=11<b for a,b in rows),1)

    def test_20_active_heap_and_sweep_match_depth(self):
        for rows in collections():
            self.assertEqual(active_rooms(rows),depth(rows));self.assertEqual(minMeetingRoomsSweep(rows),depth(rows))

    def test_21_sweep_live_count_never_negative(self):
        for rows in collections():
            peak,trace=sweep_trace(rows)
            self.assertTrue(all(active>=0 for _,_,active in trace))
            if trace:self.assertEqual(trace[-1][2],0)
            self.assertEqual(peak,depth(rows))

    def test_22_endpoint_tie_order_changes_closed_depth(self):
        rows=[[0,1],[1,2]]
        self.assertEqual(sweep_trace(rows)[0],1);self.assertEqual(sweep_trace(rows,closed=True)[0],2)
        self.assertEqual(allocate_rooms(rows,closed=True)[0],2)

    def test_23_original_calendar_trace(self):
        peak,trace=sweep_trace([[0,30],[5,10],[15,20]])
        self.assertEqual(peak,2);self.assertEqual([r[2]for r in trace],[1,2,1,2,1,0])

    def test_24_empty_booking_policy_and_empty_input(self):
        self.assertEqual(minMeetingRooms([[5,5]]),0);self.assertEqual(minMeetingRoomsSweep([[5,5]]),0)
        self.assertEqual(allocate_rooms([[5,5]],closed=True),(1,[0]))
        self.assertEqual(allocate_rooms([]),(0,[]))

    def test_25_rooms_validate_and_preserve_inputs(self):
        rows=[[3,5],[0,1],[1,4]];before=[r[:]for r in rows]
        for f in (minMeetingRooms,active_rooms,minMeetingRoomsSweep):
            f(rows);self.assertEqual(rows,before)
            with self.assertRaises(ValueError):f([[2,1]])
        with self.assertRaises(TypeError):minMeetingRooms([[0,float('nan')]])

    def test_26_activity_selection_exhaustive_subsets(self):
        positive=tuple(r for r in SPANS if r[0]<r[1])
        for rows in collections(4,positive):
            chosen=select_activities(rows)
            self.assertEqual(len(chosen),best_activity_count(rows))
            self.assertEqual(len(set(chosen)),len(chosen))
            for a,b in zip(chosen,chosen[1:]):self.assertLessEqual(rows[a][1],rows[b][0])

    def test_27_cardinality_is_not_weighted_objective(self):
        rows=[[0,3],[0,1],[1,2]];weights=[10,4,4];chosen=select_activities(rows)
        self.assertEqual(len(chosen),2);self.assertEqual(sum(weights[i]for i in chosen),8);self.assertGreater(weights[0],8)
        with self.assertRaises(ValueError):select_activities([[1,1]])

    def test_28_remove_covered_against_all_pairs(self):
        for rows in collections():
            expected=[i for i,(a,b)in enumerate(rows)if not any(j!=i and c<=a and b<=d and ((c,d)!=(a,b)or j<i)for j,(c,d)in enumerate(rows))]
            expected.sort(key=lambda i:(rows[i][0],-rows[i][1],i))
            self.assertEqual(remove_covered(rows),expected)
            result=[rows[i]for i in expected]
            for p in PROBES:self.assertEqual(membership(result,p),membership(rows,p))

    def test_29_open_gap_and_discrete_coordinate_distinction(self):
        rows=[[1,3],[5,7]]
        self.assertTrue(membership(rows,6));self.assertTrue(membership(rows,10));self.assertFalse(membership(rows,8))
        self.assertFalse(membership([[0,0],[1,1]],1));self.assertTrue(membership([[0,1]],1))
        self.assertEqual(covered_length(rows),4)

    def test_30_overlap_pairs_are_not_union_or_peak(self):
        rows=[[0,2]]*5
        pairs=[(i,j)for i,j in it.combinations(range(5),2)if overlaps(rows[i],rows[j])]
        self.assertEqual((len(pairs),len(merge_closed(rows)),minMeetingRooms(rows)),(10,1,5))

    def test_31_coverage_length_matches_endpoint_cells(self):
        for rows in collections():
            expected=sum(membership(rows,2*cell+1)for cell in (-1,0,1))
            self.assertEqual(covered_length(rows),expected)

    def test_32_result_rows_never_alias_readonly_inputs(self):
        a,b=[[0,3],[6,9]],[[1,2],[7,8]];before=[r[:]for r in a+b]
        result=intervalIntersection(a,b)
        for row in result:row[1]+=100
        self.assertEqual(a+b,before)
        self.assertEqual(remove_covered([[0,4],[1,2],[0,4]]),[0])


if __name__=='__main__':unittest.main()
