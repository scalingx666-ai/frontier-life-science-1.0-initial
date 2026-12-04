from collections import defaultdict
import logging
from random import Random
from typing import Dict, List, Set, Tuple, Union
import warnings

from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold
from rdkit import DataStructs

from tqdm import tqdm, trange
import numpy as np

from .data import MoleculeDataset, make_mol


def generate_scaffold(mol: Union[str, Chem.Mol, Tuple[Chem.Mol, Chem.Mol]], include_chirality: bool = False) -> str:
    """
    Computes the Bemis-Murcko scaffold for a SMILES string.

    :param mol: A SMILES or an RDKit molecule.
    :param include_chirality: Whether to include chirality in the computed scaffold..
    :return: The Bemis-Murcko scaffold for the molecule.
    """
    if isinstance(mol, str):
        mol = make_mol(mol, keep_h=False, add_h=False)
    if isinstance(mol, tuple):
        mol = mol[0]
    scaffold = MurckoScaffold.MurckoScaffoldSmiles(mol=mol, includeChirality=include_chirality)

    return scaffold


def scaffold_to_smiles(mols: Union[List[str], List[Chem.Mol], List[Tuple[Chem.Mol, Chem.Mol]]],
                       use_indices: bool = False) -> Dict[str, Union[Set[str], Set[int]]]:
    """
    Computes the scaffold for each SMILES and returns a mapping from scaffolds to sets of smiles (or indices).

    :param mols: A list of SMILES or RDKit molecules.
    :param use_indices: Whether to map to the SMILES's index in :code:`mols` rather than
                        mapping to the smiles string itself. This is necessary if there are duplicate smiles.
    :return: A dictionary mapping each unique scaffold to all SMILES (or indices) which have that scaffold.
    """
    scaffolds = defaultdict(set)
    for i, mol in tqdm(enumerate(mols), total=len(mols)):
        scaffold = generate_scaffold(mol)
        if use_indices:
            scaffolds[scaffold].add(i)
        else:
            scaffolds[scaffold].add(mol)

    return scaffolds


def scaffold_split(data: MoleculeDataset,
                   sizes: Tuple[float, float, float] = (0.8, 0.1, 0.1),
                   balanced: bool = False,
                   key_molecule_index: int = 0,
                   seed: int = 0,
                   kind='scafold',
                   logger: logging.Logger = None) -> Tuple[MoleculeDataset,
                                                           MoleculeDataset,
                                                           MoleculeDataset]:
    r"""
    Splits a :class:`~chemprop.data.MoleculeDataset` by scaffold so that no molecules sharing a scaffold are in different splits.

    :param data: A :class:`MoleculeDataset`.
    :param sizes: A length-3 tuple with the proportions of data in the train, validation, and test sets.
    :param balanced: Whether to balance the sizes of scaffolds in each set rather than putting the smallest in test set.
    :param key_molecule_index: For data with multiple molecules, this sets which molecule will be considered during splitting.
    :param seed: Random seed for shuffling when doing balanced splitting.
    :param logger: A logger for recording output.
    :return: A tuple of :class:`~chemprop.data.MoleculeDataset`\ s containing the train,
             validation, and test splits of the data.
    """
    if not (len(sizes) == 3 and np.isclose(sum(sizes), 1)):
        raise ValueError(f"Invalid train/val/test splits! got: {sizes}")

    # Split
    train_size, val_size, test_size = int(sizes[0] * len(data)), int(sizes[1] * len(data)), int(sizes[2] * len(data))
    diff_len = len(data) - train_size - val_size - test_size
    train_size += diff_len
    assert len(data) == train_size + val_size + test_size
    train, val, test = [], [], []
    train_scaffold_count, val_scaffold_count, test_scaffold_count = 0, 0, 0
    train_target_count, val_target_count, test_target_count = [], [], []

    # Map from scaffold to index in the data
    key_mols = [m[key_molecule_index] for m in data.mols(flatten=False)]
    if kind == 'scafold':
        scaffold_to_indices = scaffold_to_smiles(key_mols, use_indices=True)
    elif kind == 'butina':
        cutoff = 0.2
        scaffold_to_indices = ClusterFps(key_mols, cutoff=cutoff)
        if logger is not None:
            logger.info(f"Butina tanimoto split, cutoff {cutoff}")

    # Seed randomness
    random = Random(seed)

    targets = np.array([d.targets for d in data], dtype=np.float32)
    targets = np.round(np.nanmean(targets, 0), 3)
    max_try_splits = 100
    current_split = 0
    good_split_train, good_split_val, good_split_test = False, False, False
    while not good_split_train or not good_split_val or not good_split_test:
        good_split_train, good_split_val, good_split_test = True, True, True
        train, val, test = [], [], []
        train_scaffold_count, val_scaffold_count, test_scaffold_count = 0, 0, 0
        train_target_count, val_target_count, test_target_count = [], [], []

        if balanced:  # Put stuff that's bigger than half the val/test size into train, rest just order randomly
            index_sets = list(scaffold_to_indices.values())
            big_index_sets = []
            small_index_sets = []
            for index_set in index_sets:
                if len(index_set) > val_size / 2 or len(index_set) > test_size / 2:
                    big_index_sets.append(index_set)
                else:
                    small_index_sets.append(index_set)
            random.seed(seed + current_split * 136)
            random.shuffle(big_index_sets)
            random.shuffle(small_index_sets)
            index_sets = big_index_sets + small_index_sets
        else:  # Sort from largest to smallest scaffold sets
            # index_sets = sorted(list(scaffold_to_indices.values()),
            #                     key=lambda index_set: len(index_set),
            #                     reverse=True)
            index_sets = list(scaffold_to_indices.values())
            random.seed(seed + current_split * 136)
            random.shuffle(index_sets)

        for index_set in index_sets:
            if len(train) + len(index_set) <= train_size:
                train += index_set
                train_scaffold_count += 1
                train_target_count.append(np.asarray([data[i].targets for i in index_set], dtype=np.float32))
            elif len(val) + len(index_set) <= val_size:
                val += index_set
                val_scaffold_count += 1
                val_target_count.append(np.asarray([data[i].targets for i in index_set], dtype=np.float32))
            else:
                test += index_set
                test_scaffold_count += 1
                test_target_count.append(np.asarray([data[i].targets for i in index_set], dtype=np.float32))

        if len(train) > 0:
            train_target_count = np.concatenate(train_target_count)
            train_target_count = np.round(np.nanmean(train_target_count, 0), 3)
            # good_split_train = np.allclose(train_target_count, targets, atol=0.02) & np.all(train_target_count > 0.)
        if len(val) > 0:
            val_target_count = np.concatenate(val_target_count)
            val_target_count = np.round(np.nanmean(val_target_count, 0), 3)
            # good_split_val = np.allclose(val_target_count, targets, atol=0.02) & np.all(val_target_count > 0.)
        if len(test) > 0:
            test_target_count = np.concatenate(test_target_count)
            test_target_count = np.round(np.nanmean(test_target_count, 0), 3)
            # good_split_test = np.allclose(test_target_count, targets, rtol=0.05) & np.all(test_target_count > 0.)

        if not good_split_train:
            logger.debug(f"Split try {current_split}, failed for train with {train_target_count=} and {targets=}")
        if not good_split_val:
            logger.debug(f"Split try {current_split}, failed for val with {val_target_count=} and {targets=}")
        if not good_split_test:
            logger.debug(f"Split try {current_split}, failed for test with {test_target_count=} and {targets=}")

        current_split += 1
        if current_split >= max_try_splits:
            raise RuntimeError(f"Unable to split data {train_target_count=} {val_target_count=} {test_target_count=}")

    if logger is not None:
        logger.debug(f'Total scaffolds = {len(scaffold_to_indices):,} | '
                     f'train scaffolds = {train_scaffold_count:,} | '
                     f'val scaffolds = {val_scaffold_count:,} | '
                     f'test scaffolds = {test_scaffold_count:,}')
        logger.debug(f'Total targets = {targets=} |\n'
                     f'train targets = {train_target_count=} |\n'
                     f'val targets = {val_target_count=} |\n'
                     f'test targets = {test_target_count=}\n')

    if logger is not None:
        log_scaffold_stats(data, index_sets, logger=logger)

    # Map from indices to data
    train = [data[i] for i in train]
    val = [data[i] for i in val]
    test = [data[i] for i in test]

    return MoleculeDataset(train), MoleculeDataset(val), MoleculeDataset(test)


def log_scaffold_stats(data: MoleculeDataset,
                       index_sets: List[Set[int]],
                       num_scaffolds: int = 20,
                       num_labels: int = 20,
                       min_size: int = 5,
                       logger: logging.Logger = None) -> List[Tuple[List[float], List[int]]]:
    """
    Logs and returns statistics about counts and average target values in molecular scaffolds.

    :param data: A :class:`~chemprop.data.MoleculeDataset`.
    :param index_sets: A list of sets of indices representing splits of the data.
    :param num_scaffolds: The number of scaffolds about which to display statistics.
    :param num_labels: The number of labels about which to display statistics.
    :param logger: A logger for recording output.
    :return: A list of tuples where each tuple contains a list of average target values
             across the first :code:`num_labels` labels and a list of the number of non-zero values for
             the first :code:`num_scaffolds` scaffolds, sorted in decreasing order of scaffold frequency.
    """
    if logger is not None:
        logger.debug('Label averages per scaffold, in decreasing order of scaffold frequency,'
                     f'capped at {num_scaffolds} scaffolds and {num_labels} labels:')

    stats = []
    index_sets = sorted(index_sets, key=lambda idx_set: len(idx_set), reverse=True)
    for scaffold_num, index_set in enumerate(index_sets[:num_scaffolds]):
        data_set = [data[i] for i in index_set]
        targets = np.array([d.targets for d in data_set], dtype=np.float64)

        with warnings.catch_warnings():  # Likely warning of empty slice of target has no values besides NaN
            warnings.simplefilter('ignore', category=RuntimeWarning)
            target_avgs = np.nanmean(targets, axis=0)[:num_labels]

        counts = np.count_nonzero(~np.isnan(targets), axis=0)[:num_labels]
        stats.append((target_avgs, counts))

        if logger is not None:
            for task_num, (target_avg, count) in enumerate(zip(target_avgs, counts)):
                if count < min_size:
                    break
                elif task_num == 0:
                    logger.debug(f'Scaffold {scaffold_num}')
                logger.debug(f'Task {task_num}: count = {count:,} | target average = {target_avg:.6f}')
            if count < min_size:
                break
            logger.debug('\n')

    return stats


def ClusterFps(mols, cutoff=0.2):
    fps = [Chem.RDKFingerprint(x) for x in mols]
    nfps = len(fps)
    sim_cutoff = 1. - cutoff
    nbrLists = [[] for _ in range(nfps)]
    for i in trange(1, nfps, desc="Butina split neighbor's list creation"):
        sims = np.asarray(DataStructs.BulkTanimotoSimilarity(fps[i], fps[:i]), dtype=np.float32)
        m = np.nonzero(sims > sim_cutoff)[0]
        nbrLists[i].extend(m)
        for jj in m:
            nbrLists[jj].append(i)

    cs = ClusterData(nbrLists, nfps)
    return dict(zip(list(range(len(cs))), cs))


def ClusterData(nbrLists, nPts, reordering=True):
    """  clusters the data points passed in and returns the list of clusters

    **Arguments**

      - nPts: the number of points to be used

      - distThresh: elements within this range of each other are considered
        to be neighbors

      - reordering: if this toggle is set, the number of neighbors is updated
           for the unassigned molecules after a new cluster is created such
           that always the molecule with the largest number of unassigned
           neighbors is selected as the next cluster center.

    **Returns**

      - a tuple of tuples containing information about the clusters:
         ( (cluster1_elem1, cluster1_elem2, ...),
           (cluster2_elem1, cluster2_elem2, ...),
           ...
         )
         The first element for each cluster is its centroid.

  """

    # sort by the number of neighbors:
    tLists = [(len(y), x) for x, y in enumerate(nbrLists)]
    tLists.sort(reverse=True)

    res = []
    seen = [0] * nPts
    while tLists:
        _, idx = tLists.pop(0)
        if seen[idx]:
            continue
        tRes = [idx]
        for nbr in nbrLists[idx]:
            if not seen[nbr]:
                tRes.append(nbr)
                seen[nbr] = 1
        # update the number of neighbors:
        # remove all members of the new cluster from the list of
        # neighbors and reorder the tLists
        if reordering:
            # get the list of affected molecules, i.e. all molecules
            # which have at least one of the members of the new cluster
            # as a neighbor
            nbrNbr = [nbrLists[t] for t in tRes]
            nbrNbr = frozenset().union(*nbrNbr)
            # loop over all remaining molecules in tLists but only
            # consider unassigned and affected compounds
            for x, y in enumerate(tLists):
                y1 = y[1]
                if seen[y1] or (y1 not in nbrNbr):
                    continue
                # update the number of neighbors
                nbrLists[y1] = set(nbrLists[y1]).difference(tRes)
                tLists[x] = (len(nbrLists[y1]), y1)
            # now reorder the list
            tLists.sort(reverse=True)
        res.append(tuple(tRes))
    return tuple(res)
