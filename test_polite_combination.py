
from polite_combination import PoliteCombination

solver = PoliteCombination()


def canonical_partition(partition):
    #normalizing a partition for comparison
    return frozenset(
        frozenset(block) for block in partition
    )


def canonical_pairs(pairs):
    #normalizing pairs ignoring element order
    return {frozenset(pair) for pair in pairs}


def test_bell_numbers_from_0_to_6():
    #verify bell numbers B0 through B6
    expected = [1, 1, 2, 5, 15, 52, 203]

    for n, bell_number in enumerate(expected):
        items = [f"x{i}" for i in range(n)]

        generated = list(solver.partitions(items))

        assert len(generated) == bell_number


def test_partitions_have_no_duplicates():
    #eery generated partition must be unique
    items = ["a", "b", "c", "d"]

    generated = list(solver.partitions(items))

    normalized = [
        canonical_partition(partition)
        for partition in generated
    ]

    assert len(normalized) == len(set(normalized))


def test_partitions_cover_all_items():
    #every item must appear exactly once in each partition
    items = ["a", "b", "c", "d"]

    for partition in solver.partitions(items):
        flattened = [
            item
            for block in partition
            for item in block
        ]

        assert all(block for block in partition)
        assert len(flattened) == len(items)
        assert set(flattened) == set(items)
        assert len(flattened) == len(set(flattened))


def test_arrangement_equalities_and_disequalities():
    #test a partition with two blocks
    partition = [["a", "b"], ["c"]]

    delta = solver.arrangement(partition)

    assert canonical_pairs(delta["equalities"]) == {
        frozenset(("a", "b"))
    }

    assert canonical_pairs(delta["disequalities"]) == {
        frozenset(("a", "c")),
        frozenset(("b", "c"))
    }


def test_block_of_three():
    #one block of three elements produces three equalities
    partition = [["a", "b", "c"]]

    delta = solver.arrangement(partition)

    assert canonical_pairs(delta["equalities"]) == {
        frozenset(("a", "b")),
        frozenset(("a", "c")),
        frozenset(("b", "c"))
    }

    assert delta["disequalities"] == []


def test_all_elements_separated():
    #three singleton blocks produce three disequalities
    partition = [["a"], ["b"], ["c"]]

    delta = solver.arrangement(partition)

    assert delta["equalities"] == []

    assert canonical_pairs(delta["disequalities"]) == {
        frozenset(("a", "b")),
        frozenset(("a", "c")),
        frozenset(("b", "c"))
    }


def test_empty_partition():
    #an empty partition produces no constraints
    delta = solver.arrangement([])

    assert delta == {
        "equalities": [],
        "disequalities": []
    }


def test_every_pair_appears_exactly_once():
   #for every partition of five variables: every unordered pair must occur exactly once either as an equality or a disequality
    items = ["a", "b", "c", "d", "e"]

    expected_pairs = {
        frozenset((x, y))
        for i, x in enumerate(items)
        for y in items[i + 1:]
    }

    assert len(expected_pairs) == 10

    for partition in solver.partitions(items):
        delta = solver.arrangement(partition)

        equalities = canonical_pairs(delta["equalities"])
        disequalities = canonical_pairs(delta["disequalities"])

        # no pair can be both equal and distinct
        assert equalities.isdisjoint(disequalities)

        # no repeated pairs within each category
        assert len(equalities) == len(delta["equalities"])
        assert len(disequalities) == len(delta["disequalities"])

        # every possible pair must occur exactly once
        actual_pairs = equalities | disequalities

        assert actual_pairs == expected_pairs
        assert len(actual_pairs) == 10


def test_consistency_with_partition_blocks():
    #equalities must connect elements in the same block, disequalities must connect elements in different blocks
    items = ["a", "b", "c", "d"]

    for partition in solver.partitions(items):
        delta = solver.arrangement(partition)

        block_of = {
            item: index
            for index, block in enumerate(partition)
            for item in block
        }

        for x, y in delta["equalities"]:
            assert block_of[x] == block_of[y]

        for x, y in delta["disequalities"]:
            assert block_of[x] != block_of[y]
