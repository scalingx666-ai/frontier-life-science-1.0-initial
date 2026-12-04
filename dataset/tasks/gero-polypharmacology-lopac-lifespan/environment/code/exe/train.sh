#!/bin/bash

python ../train.py --save_dir ../output/gpcr \
--data_path ../data/chembl_psyho_alpha_gpcr_smooth_full.csv \
--separate_test_path ../data/chembl_psyho_alpha_gpcr_smooth_test.csv \
--separate_val_path ../data/chembl_psyho_alpha_gpcr_smooth_test.csv \
--dataset_type classification --metric binary_cross_entropy --extra_metrics auc prc-auc --save_smiles_splits --save_preds \
--show_individual_scores --activation LeakyReLU --split_sizes 1.0 0.0 0.0 --seed 26 --bias --weight_decay 0.0 \
--batch_size 500 --max_lr 0.0003 --epochs 50 --no_features_scaling --features_generator rdkit_fast_normalized \
--features_space selected_chembl --aggregation mean --aggregation_norm 100 --depth 6 --dropout 0.0 --ffn_num_layers 3 \
--hidden_size 1000 --warmup_epochs 5 --densenet_batch_norm --ffn_hidden_size 20 --ffn_num_layers 13 --densenet
