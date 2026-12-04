#!/bin/bash

#
# Predict dataset in .csv or .tsv format
# The results will be stored in `path_to_model_dir`
# > ./predict.sh <input_file> <output_folder>
#

REPO="$(dirname "$(which "$0")")"
REPO=$(realpath "$REPO")
REPO=$(dirname "$REPO")

if [ $# -gt 1 ]
then
  output=$1
  mkdir $output
else
  echo "Usage: ./predict.sh <input_file> <output_folder>"
  exit
fi

# Save original arguments
original_args=("$@")

if [ -z "$chemprop" ]
then
      chemprop=$REPO/predict.py
fi

gpu_str=''
while [[ $# -gt 0 ]]; do
    if [[ "$1" == "--gpu" ]]; then
        gpu_str="--gpu $2"
        break  # Stop checking once we find "--gpu 1"
    fi
    shift  # Move to the next argument
done
# Reset arguments
set -- "${original_args[@]}"

# Predict test set
python $chemprop --test_path $1 --preds_path $2 --features_generator rdkit_fast_normalized \
--features_space selected_chembl --checkpoint_path $REPO/model_dump/model.pt --no_features_scaling $gpu_str
