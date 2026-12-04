#!/bin/bash

python ../hyperparameter_optimization.py --num_iters 50 --save_dir \
 ../output/hyperparameters  --config_save_path ../model_dump/best.json \
 --log_dir ../output/hyperparameters --data_path ../data/chembl_psyho_alpha_gpcr_smooth_train.csv \
 --separate_test_path ../data/chembl_psyho_alpha_gpcr_smooth_test.csv \
 --dataset_type classification --split_type scaffold_butina --metric binary_cross_entropy --extra_metrics auc prc-auc \
 --save_smiles_splits --save_preds --show_individual_scores --activation LeakyReLU --split_sizes 0.9 0.1 0.0 \
 --seed 26 --num_folds 3 --bias --weight_decay 0.0 --batch_size 500 --max_lr 0.0003 --epochs 50 --no_features_scaling \
 --features_generator rdkit_fast_normalized --features_space selected_chembl --data_split_seed 28 --densenet \
 --search_parameter_keywords depth dropout hidden_size ffn_hidden_size ffn_num_layers densenet_batch_norm \
 --additional_params_dict '{"ffn_hidden_size": {"low":16, "high":56, "q":4}, "ffn_num_layers": {"low":1, "high":16, "q":1}, "hidden_size": {"low":800, "high":1600, "q":200}}'
