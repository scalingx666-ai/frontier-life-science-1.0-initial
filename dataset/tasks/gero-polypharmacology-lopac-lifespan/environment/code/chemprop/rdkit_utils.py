from rdkit import Chem
from rdkit.Chem.MolStandardize.rdMolStandardize import StandardizeSmiles, SuperParent


Chem.rdBase.DisableLog('rdApp.*')  # disable rdkit logs


def make_mol(s: str, keep_h: bool, add_h: bool):
    """
    Builds an RDKit molecule from a SMILES string.
    
    :param s: SMILES string.
    :param keep_h: Boolean whether to keep hydrogens in the input smiles. This does not add hydrogens, it only keeps them if they are specified.
    :return: RDKit molecule.
    """
    if keep_h:
        mol = Chem.MolFromSmiles(s, sanitize = False)
        Chem.SanitizeMol(mol, sanitizeOps = Chem.SanitizeFlags.SANITIZE_ALL^Chem.SanitizeFlags.SANITIZE_ADJUSTHS)
    else:
        mol = Chem.MolFromSmiles(s)
    if add_h:
        mol = Chem.AddHs(mol)
    return mol


def standardize_smile(smile: str) -> str:
    """ Standardize smile using molvs algorithm and fast implementation from rdkit """
    try:
        smile = StandardizeSmiles(smile)
        mol = Chem.MolFromSmiles(smile, sanitize=False)
        mol = SuperParent(mol)
        return Chem.MolToSmiles(mol, isomericSmiles=True)
    except (Chem.rdchem.KekulizeException, Chem.rdchem.AtomValenceException):
        return ''
