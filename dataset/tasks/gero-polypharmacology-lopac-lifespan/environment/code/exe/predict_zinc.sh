#!/bin/bash

# Download ZINC files to local folder
#
# Predict ZINC with a model locate in `path_to_model_dir`
# The results will be stored in `path_to_model_dir`
# > ./predict_zinc.sh output_dir --zinc zinc_dir --gpu 0

REPO="$(dirname "$(which "$0")")"
REPO="$(realpath $REPO)"
REPO=$(dirname "$REPO")

if [ $# -gt 0 ]
then
  output=$1
  mkdir $output
else
  echo "Usage: ./predict_zinc.sh output_dir [--zinc <zinc_dir>]"
  exit
fi

if [ -z "$chemprop" ]
then
      chemprop=$REPO/predict.py
fi

gpu_str=''
zinc_dir="$REPO/data/zinc/in_stock"
while [[ $# -gt 0 ]]; do
    if [[ "$1" == "--gpu" ]]; then
        gpu_str="--gpu $2"
        break  # Stop checking once we find "--gpu 1"
    fi
    if [[ "$1" == "--zinc" ]]; then
        zinc_dir="$2"
        break  # Stop checking once we find "--gpu 1"
    fi
    shift  # Move to the next argument
done

for filename in $zinc_dir/*/*.txt; do
    base=$(basename "$filename" .txt)
    pred_path="$output/$base.csv"
    if [[ ! -f "$filename" ]]; then
        echo "Input file doesn't exist $filename"
        continue
    fi
    if [[ ! -f $pred_path ]]; then
        echo $base, `wc -l $filename`
        python3 $chemprop --test_path $filename --preds_path $pred_path --checkpoint_dir $REPO/model_dump/ --no_features_scaling \
        --features_generator rdkit_fast_normalized --features_space selected_chembl --drop_extra_columns \
        --batch_size 2000 --standardize_smiles --skip_invalid_smiles $gpu_str
    else
      echo "File exists $pred_path"
    fi
done
