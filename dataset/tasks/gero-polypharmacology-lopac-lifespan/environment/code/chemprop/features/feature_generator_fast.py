import numpy as np
import pandas as pd
from tqdm.auto import tqdm
import rdkit
from rdkit.Chem import GraphDescriptors, Descriptors, rdMolDescriptors
from rdkit.Chem.EState import EState_VSA
import scipy.stats
from joblib import Parallel, delayed
import importlib

from .cdf_dist import dists as cdf_dist


class BoostWrapper(object):
    """ Help joblib to deal with boost functions """
    def __init__(self, method_name, module_name):
        self.method_name = method_name
        self.module = importlib.import_module(module_name)

    @property
    def method(self):
        return getattr(self.module, self.method_name)

    def __call__(self, *args, **kwargs):
        return self.method(*args, **kwargs)


def get_feature_from_space(feature_space):

    if feature_space == 'rdkit':
        return list(cdf_dist.keys())
    elif feature_space == 'selected_chembl':
        # see notebook Select_rdkit_descriptors
        return ['EState_VSA4', 'VSA_EState8', 'EState_VSA8', 'SMR_VSA6', 'PEOE_VSA8',
                 'fr_piperzine', 'NumSaturatedRings', 'fr_COO2', 'PEOE_VSA1', 'NHOHCount',
                 'fr_Al_OH', 'VSA_EState7', 'EState_VSA5', 'EState_VSA7', 'MolLogP',
                 'PEOE_VSA7', 'PEOE_VSA6', 'FpDensityMorgan2', 'fr_para_hydroxylation',
                 'fr_unbrch_alkane', 'NumAromaticRings', 'NumAromaticHeterocycles',
                 'fr_Ar_NH', 'fr_bicyclic', 'SMR_VSA9', 'PEOE_VSA10', 'fr_pyridine', 'fr_ArN',
                 'PEOE_VSA4', 'SMR_VSA2', 'SMR_VSA4', 'SlogP_VSA4', 'fr_Ndealkylation2',
                 'FractionCSP3', 'SlogP_VSA5', 'NumSaturatedCarbocycles', 'PEOE_VSA5',
                 'fr_thiophene', 'fr_aryl_methyl', 'fr_imidazole', 'fr_Ndealkylation1',
                 'fr_sulfide', 'HeavyAtomCount', 'SMR_VSA3', 'SMR_VSA10', 'fr_aniline',
                 'VSA_EState2', 'MaxPartialCharge', 'MaxAbsEStateIndex', 'PEOE_VSA3',
                 'EState_VSA6', 'fr_urea', 'EState_VSA3', 'PEOE_VSA9', 'EState_VSA9',
                 'fr_morpholine', 'PEOE_VSA11', 'fr_ketone', 'SlogP_VSA7', 'fr_halogen',
                 'fr_methoxy', 'MinPartialCharge', 'VSA_EState5', 'MinAbsEStateIndex',
                 'EState_VSA2', 'PEOE_VSA2', 'fr_amide', 'PEOE_VSA13',
                 'fr_phenol_noOrthoHbond', 'PEOE_VSA12', 'SlogP_VSA3', 'fr_sulfonamd',
                 'VSA_EState9', 'fr_allylic_oxid']
    elif isinstance(feature_space, (list, tuple, np.ndarray)):
        return feature_space
    else:
        raise ValueError("")


def get_descriptors_fast(smiles_or_mols, feature_space='rdkit', fillna=True, normalize=True, n_jobs=4,
                         as_pandas=True, verbose=True, rdkit_features=None):
    def get_descriptors_func(module, descriptor):
        try:
            func = getattr(module, descriptor)
        except AttributeError:
            func = None
        return func

    if rdkit_features is  None:
        # infer features from presets
          rdkit_features = get_feature_from_space(feature_space)

    if isinstance(smiles_or_mols[0], str):  # Convert smiles to mols
        mols = Parallel(n_jobs=n_jobs)(delayed(BoostWrapper('MolFromSmiles', 'rdkit.Chem'))(x) for x in
                                       tqdm(smiles_or_mols, "Converting mols", disable=not verbose))
    elif isinstance(smiles_or_mols[0], rdkit.Chem.rdchem.Mol):
        mols = smiles_or_mols
    else:
        raise TypeError(f"Type of molecules {type(smiles_or_mols[0])} is unknown")

    # Allocate functions and Normalization
    rdkit_modules = [GraphDescriptors, EState_VSA, Descriptors, rdMolDescriptors]
    func_list = []
    normalization_list = []
    for feature in rdkit_features:
        func = None
        module = None
        for module in rdkit_modules:
            func = get_descriptors_func(module, feature)
            if func is not None:
                break
        if func is None:
            raise ValueError(f"{feature=}is not found in modules {rdkit_modules}")
        func_list.append((module, feature))

        if normalize:
            assert feature in cdf_dist
            dist, params, minV, maxV, avg, std = cdf_dist[feature]
            dist_func = getattr(scipy.stats, dist)

            def func_norm(x, cdist=dist_func, min_clip=minV, max_clip=maxV, arg=params[:-2],
                          loc=params[-2], scale=params[-1]):
                x = np.clip(x, min_clip, max_clip)
                return cdist.cdf(x, *arg, loc=loc, scale=scale)

            normalization_list.append(func_norm)

    def mols_to_descriptor(module_name, func_name, mols):
        dfunc = getattr(module_name, func_name)
        descriptor = np.array([dfunc(mol) for mol in mols], dtype=np.float32)
        return descriptor

    descriptors = Parallel(n_jobs=n_jobs)(delayed(mols_to_descriptor)(module_name, func_name, mols)
                                          for module_name, func_name in
                                          tqdm(func_list, "Computing descriptors", disable=not verbose))
    if normalize:
        descriptors = Parallel(n_jobs=n_jobs)(delayed(norm)(val)
                                              for norm, val in tqdm(zip(normalization_list, descriptors),
                                                                    "Normalizing descriptors", total=len(descriptors),
                                                                     disable=not verbose))
    descriptors = np.array(descriptors, dtype=np.float32).T
    if fillna:
        descriptors[~np.isfinite(descriptors)] = 0.
    if as_pandas:
        descriptors = pd.DataFrame(descriptors, columns=rdkit_features)
    return descriptors
