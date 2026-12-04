#!/bin/bash

#
# Predict LOPAC molecules with a model locate in `path_to_model_dir`
# The results will be stored in `path_to_model_dir`
# > ./generate_preds.sh path_to_model_dir fold_number
# if chemprop is located in different dir use:
# > chemprop=path_to_cheprop_predict.py ./generate_preds.sh path_to_model_dir fold_number

# Set some defaults
if [ -z "$chemprop" ]
then
      chemprop=/data/avchaciov/libspython/chemprop/predict.py
fi

if [ -z "$gpu" ]
then
      gpu=0
fi

if [ -z "$2" ]
then
  fold=0
else
  fold=$2
fi

if [ -z "$lopac" ]
then
      lopac=/data/avchaciov/projects/chemistry/chemprop/lopac_chemprop.csv
fi


dumpdir=$1/fold_$fold

# Predict lopac
python $chemprop --test_path $lopac \
--preds_path $dumpdir/lopac_preds.csv --checkpoint_dir $dumpdir --no_features_scaling --no_cuda  \
--features_generator rdkit_fast_normalized --features_space selected_chembl --standardize_smiles

