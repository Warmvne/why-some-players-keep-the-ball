# Annexe M4e — Associations entre Body Pose et issues de possession

L’annexe présente 140 estimations prévues pour 35 signaux et trois issues. La conservation est estimée sous deux labels, ce qui donne 35 × (2 + 1 + 1) = 140 tests prévus. La correction de Benjamini–Hochberg utilise une seule famille de **140 tests** avec p calculable. Les IC à 95 % sont individuels. Le tableau 1 reprend cinq signaux issus de la synthèse du notebook 09 et leurs résultats ci-dessous, sans tests supplémentaires.

- **Conservation, proxy CIES**. Passe réussie, possession individuelle suivie d’une autre possession de la même équipe selon le marqueur SkillCorner, tir ou faute obtenue. Il s’agit du proxy du notebook 08, fondé sur la possession individuelle. Le CIES MR 93 étudie des épisodes de pression.
- **Conservation, strict**. Passe réussie, tir ou faute obtenue, selon le notebook 01.
- **Passe vers l’avant**. Passe dont `pass_direction` vaut `forward`, parmi les possessions terminées par une passe de direction connue.
- **Valeur créée**. Variation d’EPV pour l’équipe en possession, `possession_epv_delta_for`, après retrait de la prédiction du modèle de contexte.

Les modèles de contexte sont ajustés sur les 18 matchs sans pose avec les variables initiales des notebooks 08 et 09. Les associations sont estimées dans les deux matchs Body Pose, avec effet fixe équipe et erreurs-types groupées par joueur. Pour la conservation et les passes vers l’avant, l’effet est un odds ratio pour une hausse d’un écart-type du signal. Pour la valeur, l’effet est exprimé en écarts-types du résidu d’EPV pour la même hausse. Un rapport de 1 ou un effet EPV de 0 correspond à l’absence d’association dans le modèle. L’effectif correspond à l’échantillon effectivement ajusté.

Le catalogue combine les 25 signaux de 08 avec les 10 nouveaux signaux de 09. On conserve les filtres de population du notebook 08 pour ses 25 signaux. Pour les 10 autres, on utilise les valeurs exploitables des fenêtres calculées dans 09. Les estimations regroupent les niveaux de pression et contrôlent le niveau initial. Elles sont exploratoires, en particulier pour les mesures prises pendant la possession. Un angle plus élevé vers le but traduit un bassin **moins** orienté vers le but.

| signal | libellé | issue | n | joueurs | effet | IC 95 % bas | IC 95 % haut | p | q BH | statut |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `n_scans` | Scans (3 s avant) | Conservation · CIES | 1206 | 60 | 1.145 | 0.925 | 1.418 | 0.2128 | 0.5705 | OK |
| `n_scans` | Scans (3 s avant) | Conservation · strict | 1206 | 60 | 1.173 | 0.967 | 1.423 | 0.1053 | 0.4737 | OK |
| `n_scans` | Scans (3 s avant) | Passe vers l’avant | 949 | 58 | 0.906 | 0.752 | 1.092 | 0.2994 | 0.6889 | OK |
| `n_scans` | Scans (3 s avant) | Valeur créée | 1198 | 60 | -0.064 | -0.135 | 0.007 | 0.07723 | 0.4159 | OK |
| `last_scan_age` | Âge du dernier scan | Conservation · CIES | 1206 | 60 | 0.909 | 0.734 | 1.125 | 0.3804 | 0.7296 | OK |
| `last_scan_age` | Âge du dernier scan | Conservation · strict | 1206 | 60 | 0.885 | 0.740 | 1.059 | 0.1828 | 0.5705 | OK |
| `last_scan_age` | Âge du dernier scan | Passe vers l’avant | 949 | 58 | 1.150 | 0.982 | 1.346 | 0.08234 | 0.427 | OK |
| `last_scan_age` | Âge du dernier scan | Valeur créée | 1198 | 60 | 0.021 | -0.043 | 0.084 | 0.5186 | 0.8127 | OK |
| `scan_amplitude` | Amplitude des rotations de tête | Conservation · CIES | 1206 | 60 | 1.074 | 0.896 | 1.289 | 0.4407 | 0.7616 | OK |
| `scan_amplitude` | Amplitude des rotations de tête | Conservation · strict | 1206 | 60 | 1.103 | 0.908 | 1.340 | 0.3214 | 0.7097 | OK |
| `scan_amplitude` | Amplitude des rotations de tête | Passe vers l’avant | 949 | 58 | 0.855 | 0.721 | 1.014 | 0.07149 | 0.4149 | OK |
| `scan_amplitude` | Amplitude des rotations de tête | Valeur créée | 1198 | 60 | -0.017 | -0.092 | 0.059 | 0.6667 | 0.8485 | OK |
| `head_down_last1s` | Tête baissée (dernière seconde) | Conservation · CIES | 1205 | 60 | 1.101 | 0.951 | 1.274 | 0.1999 | 0.5705 | OK |
| `head_down_last1s` | Tête baissée (dernière seconde) | Conservation · strict | 1205 | 60 | 1.045 | 0.924 | 1.181 | 0.485 | 0.8083 | OK |
| `head_down_last1s` | Tête baissée (dernière seconde) | Passe vers l’avant | 949 | 58 | 1.034 | 0.889 | 1.203 | 0.6652 | 0.8485 | OK |
| `head_down_last1s` | Tête baissée (dernière seconde) | Valeur créée | 1197 | 60 | 0.021 | -0.028 | 0.069 | 0.4016 | 0.752 | OK |
| `hip_turn_last1s` | Rotation du bassin (dernière seconde) | Conservation · CIES | 1388 | 60 | 1.048 | 0.893 | 1.230 | 0.5677 | 0.8127 | OK |
| `hip_turn_last1s` | Rotation du bassin (dernière seconde) | Conservation · strict | 1388 | 60 | 1.086 | 0.917 | 1.286 | 0.3396 | 0.7097 | OK |
| `hip_turn_last1s` | Rotation du bassin (dernière seconde) | Passe vers l’avant | 1094 | 59 | 0.922 | 0.789 | 1.078 | 0.3099 | 0.6997 | OK |
| `hip_turn_last1s` | Rotation du bassin (dernière seconde) | Valeur créée | 1380 | 60 | 0.004 | -0.029 | 0.038 | 0.7933 | 0.8916 | OK |
| `orient_goal_t0` | Angle bassin / but adverse | Conservation · CIES | 1819 | 61 | 1.048 | 0.913 | 1.202 | 0.5095 | 0.8127 | OK |
| `orient_goal_t0` | Angle bassin / but adverse | Conservation · strict | 1819 | 61 | 1.011 | 0.890 | 1.149 | 0.8651 | 0.9176 | OK |
| `orient_goal_t0` | Angle bassin / but adverse | Passe vers l’avant | 1380 | 61 | 0.745 | 0.658 | 0.842 | 2.785e-06 | 0.000195 | OK |
| `orient_goal_t0` | Angle bassin / but adverse | Valeur créée | 1806 | 61 | -0.022 | -0.066 | 0.022 | 0.3291 | 0.7097 | OK |
| `orient_presser_t0` | Angle bassin / presseur | Conservation · CIES | 1819 | 61 | 0.966 | 0.835 | 1.119 | 0.6474 | 0.8485 | OK |
| `orient_presser_t0` | Angle bassin / presseur | Conservation · strict | 1819 | 61 | 1.019 | 0.881 | 1.180 | 0.7961 | 0.8916 | OK |
| `orient_presser_t0` | Angle bassin / presseur | Passe vers l’avant | 1380 | 61 | 0.813 | 0.710 | 0.931 | 0.002856 | 0.07213 | OK |
| `orient_presser_t0` | Angle bassin / presseur | Valeur créée | 1806 | 61 | -0.068 | -0.125 | -0.011 | 0.01975 | 0.2186 | OK |
| `torso_twist_t0` | Torsion épaules / bassin | Conservation · CIES | 1819 | 61 | 0.948 | 0.849 | 1.060 | 0.3496 | 0.7197 | OK |
| `torso_twist_t0` | Torsion épaules / bassin | Conservation · strict | 1819 | 61 | 1.042 | 0.919 | 1.183 | 0.5201 | 0.8127 | OK |
| `torso_twist_t0` | Torsion épaules / bassin | Passe vers l’avant | 1380 | 61 | 1.152 | 1.017 | 1.304 | 0.02585 | 0.2412 | OK |
| `torso_twist_t0` | Torsion épaules / bassin | Valeur créée | 1806 | 61 | -0.008 | -0.049 | 0.033 | 0.6985 | 0.8504 | OK |
| `trunk_lean_t0` | Inclinaison du tronc | Conservation · CIES | 1819 | 61 | 1.102 | 0.972 | 1.249 | 0.128 | 0.5175 | OK |
| `trunk_lean_t0` | Inclinaison du tronc | Conservation · strict | 1819 | 61 | 1.054 | 0.932 | 1.192 | 0.4056 | 0.752 | OK |
| `trunk_lean_t0` | Inclinaison du tronc | Passe vers l’avant | 1380 | 61 | 0.983 | 0.864 | 1.118 | 0.7917 | 0.8916 | OK |
| `trunk_lean_t0` | Inclinaison du tronc | Valeur créée | 1806 | 61 | 0.014 | -0.035 | 0.063 | 0.5821 | 0.8149 | OK |
| `lean_to_presser_t0` | Tronc penché vers le presseur | Conservation · CIES | 1819 | 61 | 0.962 | 0.848 | 1.091 | 0.5446 | 0.8127 | OK |
| `lean_to_presser_t0` | Tronc penché vers le presseur | Conservation · strict | 1819 | 61 | 0.919 | 0.809 | 1.043 | 0.1894 | 0.5705 | OK |
| `lean_to_presser_t0` | Tronc penché vers le presseur | Passe vers l’avant | 1380 | 61 | 1.188 | 1.042 | 1.355 | 0.01002 | 0.1403 | OK |
| `lean_to_presser_t0` | Tronc penché vers le presseur | Valeur créée | 1806 | 61 | 0.064 | 0.029 | 0.099 | 0.0003611 | 0.01685 | OK |
| `lean_fwd_t0` | Tronc penché vers l'avant | Conservation · CIES | 1819 | 61 | 1.084 | 0.950 | 1.237 | 0.2292 | 0.5734 | OK |
| `lean_fwd_t0` | Tronc penché vers l'avant | Conservation · strict | 1819 | 61 | 0.992 | 0.879 | 1.120 | 0.8964 | 0.9425 | OK |
| `lean_fwd_t0` | Tronc penché vers l'avant | Passe vers l’avant | 1380 | 61 | 1.034 | 0.907 | 1.179 | 0.6162 | 0.8232 | OK |
| `lean_fwd_t0` | Tronc penché vers l'avant | Valeur créée | 1806 | 61 | 0.028 | -0.015 | 0.072 | 0.2014 | 0.5705 | OK |
| `lean_side_t0` | Tronc penché sur le côté | Conservation · CIES | 1819 | 61 | 1.071 | 0.944 | 1.214 | 0.2862 | 0.6791 | OK |
| `lean_side_t0` | Tronc penché sur le côté | Conservation · strict | 1819 | 61 | 1.055 | 0.938 | 1.187 | 0.3709 | 0.7274 | OK |
| `lean_side_t0` | Tronc penché sur le côté | Passe vers l’avant | 1380 | 61 | 0.996 | 0.853 | 1.162 | 0.9584 | 0.9794 | OK |
| `lean_side_t0` | Tronc penché sur le côté | Valeur créée | 1806 | 61 | -0.033 | -0.066 | -0.000 | 0.04774 | 0.3342 | OK |
| `knee_flex_t0` | Flexion du genou d'appui | Conservation · CIES | 1819 | 61 | 1.041 | 0.917 | 1.183 | 0.5325 | 0.8127 | OK |
| `knee_flex_t0` | Flexion du genou d'appui | Conservation · strict | 1819 | 61 | 1.074 | 0.946 | 1.218 | 0.2695 | 0.6506 | OK |
| `knee_flex_t0` | Flexion du genou d'appui | Passe vers l’avant | 1380 | 61 | 1.017 | 0.889 | 1.165 | 0.8026 | 0.8918 | OK |
| `knee_flex_t0` | Flexion du genou d'appui | Valeur créée | 1806 | 61 | -0.033 | -0.068 | 0.003 | 0.06862 | 0.4149 | OK |
| `crouch_t0` | Hauteur du bassin | Conservation · CIES | 1819 | 61 | 1.030 | 0.897 | 1.182 | 0.6794 | 0.8499 | OK |
| `crouch_t0` | Hauteur du bassin | Conservation · strict | 1819 | 61 | 1.000 | 0.865 | 1.157 | 0.9961 | 0.9961 | OK |
| `crouch_t0` | Hauteur du bassin | Passe vers l’avant | 1380 | 61 | 1.144 | 0.976 | 1.340 | 0.09713 | 0.4689 | OK |
| `crouch_t0` | Hauteur du bassin | Valeur créée | 1806 | 61 | 0.024 | -0.021 | 0.068 | 0.3002 | 0.6889 | OK |
| `stance_width_t0` | Largeur d'appui | Conservation · CIES | 1819 | 61 | 0.968 | 0.840 | 1.115 | 0.6507 | 0.8485 | OK |
| `stance_width_t0` | Largeur d'appui | Conservation · strict | 1819 | 61 | 0.976 | 0.856 | 1.113 | 0.7181 | 0.8607 | OK |
| `stance_width_t0` | Largeur d'appui | Passe vers l’avant | 1380 | 61 | 1.022 | 0.897 | 1.165 | 0.744 | 0.8679 | OK |
| `stance_width_t0` | Largeur d'appui | Valeur créée | 1806 | 61 | -0.015 | -0.064 | 0.034 | 0.5491 | 0.8127 | OK |
| `back_foot_reception` | Réception pied arrière | Conservation · CIES | 1402 | 60 | 0.828 | 0.696 | 0.986 | 0.03411 | 0.2984 | OK |
| `back_foot_reception` | Réception pied arrière | Conservation · strict | 1402 | 60 | 0.862 | 0.745 | 0.997 | 0.04578 | 0.3342 | OK |
| `back_foot_reception` | Réception pied arrière | Passe vers l’avant | 1101 | 59 | 0.929 | 0.799 | 1.080 | 0.3373 | 0.7097 | OK |
| `back_foot_reception` | Réception pied arrière | Valeur créée | 1396 | 60 | -0.033 | -0.078 | 0.011 | 0.1451 | 0.5344 | OK |
| `arm_to_presser_t0` | Bras vers le presseur | Conservation · CIES | 1819 | 61 | 0.903 | 0.791 | 1.032 | 0.1336 | 0.5196 | OK |
| `arm_to_presser_t0` | Bras vers le presseur | Conservation · strict | 1819 | 61 | 0.944 | 0.840 | 1.061 | 0.3352 | 0.7097 | OK |
| `arm_to_presser_t0` | Bras vers le presseur | Passe vers l’avant | 1380 | 61 | 1.043 | 0.904 | 1.203 | 0.5655 | 0.8127 | OK |
| `arm_to_presser_t0` | Bras vers le presseur | Valeur créée | 1806 | 61 | -0.000 | -0.045 | 0.044 | 0.9955 | 0.9961 | OK |
| `arm_span_t0` | Envergure des bras | Conservation · CIES | 1819 | 61 | 0.801 | 0.695 | 0.922 | 0.001962 | 0.06868 | OK |
| `arm_span_t0` | Envergure des bras | Conservation · strict | 1819 | 61 | 0.903 | 0.797 | 1.024 | 0.1117 | 0.4737 | OK |
| `arm_span_t0` | Envergure des bras | Passe vers l’avant | 1380 | 61 | 1.131 | 1.005 | 1.272 | 0.04086 | 0.3342 | OK |
| `arm_span_t0` | Envergure des bras | Valeur créée | 1806 | 61 | -0.016 | -0.068 | 0.037 | 0.5514 | 0.8127 | OK |
| `shield_angle_t0` | Corps entre ballon et presseur | Conservation · CIES | 1819 | 61 | 1.015 | 0.876 | 1.177 | 0.8422 | 0.9001 | OK |
| `shield_angle_t0` | Corps entre ballon et presseur | Conservation · strict | 1819 | 61 | 1.055 | 0.921 | 1.208 | 0.4397 | 0.7616 | OK |
| `shield_angle_t0` | Corps entre ballon et presseur | Passe vers l’avant | 1380 | 61 | 0.845 | 0.732 | 0.976 | 0.02186 | 0.2186 | OK |
| `shield_angle_t0` | Corps entre ballon et presseur | Valeur créée | 1806 | 61 | -0.056 | -0.102 | -0.011 | 0.01467 | 0.1868 | OK |
| `ball_foot_dist_t0` | Distance ballon – pied | Conservation · CIES | 1828 | 61 | 0.942 | 0.827 | 1.074 | 0.3741 | 0.7274 | OK |
| `ball_foot_dist_t0` | Distance ballon – pied | Conservation · strict | 1828 | 61 | 0.992 | 0.873 | 1.128 | 0.9054 | 0.9425 | OK |
| `ball_foot_dist_t0` | Distance ballon – pied | Passe vers l’avant | 1384 | 61 | 0.880 | 0.765 | 1.013 | 0.07409 | 0.4149 | OK |
| `ball_foot_dist_t0` | Distance ballon – pied | Valeur créée | 1815 | 61 | -0.011 | -0.066 | 0.044 | 0.6946 | 0.8504 | OK |
| `shield_angle_during` | Protection pendant la possession | Conservation · CIES | 1439 | 61 | 1.017 | 0.877 | 1.178 | 0.8266 | 0.9001 | OK |
| `shield_angle_during` | Protection pendant la possession | Conservation · strict | 1439 | 61 | 1.029 | 0.895 | 1.183 | 0.686 | 0.8499 | OK |
| `shield_angle_during` | Protection pendant la possession | Passe vers l’avant | 1108 | 61 | 0.837 | 0.719 | 0.975 | 0.02186 | 0.2186 | OK |
| `shield_angle_during` | Protection pendant la possession | Valeur créée | 1430 | 61 | 0.007 | -0.060 | 0.074 | 0.8387 | 0.9001 | OK |
| `crouch_during` | Hauteur du bassin (pendant) | Conservation · CIES | 1439 | 61 | 1.167 | 0.996 | 1.369 | 0.05673 | 0.3782 | OK |
| `crouch_during` | Hauteur du bassin (pendant) | Conservation · strict | 1439 | 61 | 1.129 | 0.951 | 1.342 | 0.1664 | 0.5705 | OK |
| `crouch_during` | Hauteur du bassin (pendant) | Passe vers l’avant | 1108 | 61 | 1.045 | 0.881 | 1.238 | 0.616 | 0.8232 | OK |
| `crouch_during` | Hauteur du bassin (pendant) | Valeur créée | 1430 | 61 | -0.080 | -0.159 | -0.001 | 0.04637 | 0.3342 | OK |
| `arm_to_presser_during` | Bras vers le presseur (pendant) | Conservation · CIES | 1439 | 61 | 0.902 | 0.767 | 1.062 | 0.2157 | 0.5705 | OK |
| `arm_to_presser_during` | Bras vers le presseur (pendant) | Conservation · strict | 1439 | 61 | 0.879 | 0.752 | 1.027 | 0.1046 | 0.4737 | OK |
| `arm_to_presser_during` | Bras vers le presseur (pendant) | Passe vers l’avant | 1108 | 61 | 1.084 | 0.953 | 1.233 | 0.2181 | 0.5705 | OK |
| `arm_to_presser_during` | Bras vers le presseur (pendant) | Valeur créée | 1430 | 61 | -0.010 | -0.048 | 0.028 | 0.6174 | 0.8232 | OK |
| `hip_turn_during` | Rotation du bassin (pendant) | Conservation · CIES | 1433 | 61 | 1.048 | 0.907 | 1.212 | 0.5237 | 0.8127 | OK |
| `hip_turn_during` | Rotation du bassin (pendant) | Conservation · strict | 1433 | 61 | 1.049 | 0.912 | 1.207 | 0.5016 | 0.8127 | OK |
| `hip_turn_during` | Rotation du bassin (pendant) | Passe vers l’avant | 1105 | 61 | 0.814 | 0.696 | 0.951 | 0.009751 | 0.1403 | OK |
| `hip_turn_during` | Rotation du bassin (pendant) | Valeur créée | 1424 | 61 | 0.018 | -0.033 | 0.069 | 0.4827 | 0.8083 | OK |
| `open_time` | Moment d'ouverture du corps | Conservation · CIES | 1261 | 60 | 0.872 | 0.751 | 1.012 | 0.07044 | 0.4149 | OK |
| `open_time` | Moment d'ouverture du corps | Conservation · strict | 1261 | 60 | 0.841 | 0.750 | 0.943 | 0.003091 | 0.07213 | OK |
| `open_time` | Moment d'ouverture du corps | Passe vers l’avant | 984 | 58 | 0.995 | 0.850 | 1.166 | 0.953 | 0.9794 | OK |
| `open_time` | Moment d'ouverture du corps | Valeur créée | 1254 | 60 | 0.026 | -0.014 | 0.065 | 0.202 | 0.5705 | OK |
| `lean_min_late` | Inclinaison minimale autour de t0 | Conservation · CIES | 1826 | 61 | 1.048 | 0.938 | 1.170 | 0.4083 | 0.752 | OK |
| `lean_min_late` | Inclinaison minimale autour de t0 | Conservation · strict | 1826 | 61 | 1.018 | 0.917 | 1.129 | 0.7404 | 0.8679 | OK |
| `lean_min_late` | Inclinaison minimale autour de t0 | Passe vers l’avant | 1382 | 61 | 0.983 | 0.849 | 1.138 | 0.8175 | 0.9001 | OK |
| `lean_min_late` | Inclinaison minimale autour de t0 | Valeur créée | 1812 | 61 | -0.011 | -0.041 | 0.019 | 0.4548 | 0.7765 | OK |
| `com_forward` | Bassin projeté devant les appuis | Conservation · CIES | 1832 | 61 | 0.980 | 0.880 | 1.093 | 0.7193 | 0.8607 | OK |
| `com_forward` | Bassin projeté devant les appuis | Conservation · strict | 1832 | 61 | 0.969 | 0.861 | 1.090 | 0.5989 | 0.8232 | OK |
| `com_forward` | Bassin projeté devant les appuis | Passe vers l’avant | 1386 | 61 | 0.937 | 0.842 | 1.042 | 0.2294 | 0.5734 | OK |
| `com_forward` | Bassin projeté devant les appuis | Valeur créée | 1818 | 61 | 0.026 | -0.030 | 0.083 | 0.3631 | 0.7263 | OK |
| `com_to_presser` | Bassin projeté vers le presseur | Conservation · CIES | 1832 | 61 | 0.907 | 0.790 | 1.042 | 0.1697 | 0.5705 | OK |
| `com_to_presser` | Bassin projeté vers le presseur | Conservation · strict | 1832 | 61 | 0.963 | 0.843 | 1.099 | 0.574 | 0.8127 | OK |
| `com_to_presser` | Bassin projeté vers le presseur | Passe vers l’avant | 1386 | 61 | 1.021 | 0.923 | 1.130 | 0.6846 | 0.8499 | OK |
| `com_to_presser` | Bassin projeté vers le presseur | Valeur créée | 1818 | 61 | -0.006 | -0.048 | 0.037 | 0.7934 | 0.8916 | OK |
| `stagger_presser` | Appuis décalés dans l’axe du presseur | Conservation · CIES | 1832 | 61 | 0.963 | 0.831 | 1.116 | 0.6161 | 0.8232 | OK |
| `stagger_presser` | Appuis décalés dans l’axe du presseur | Conservation · strict | 1832 | 61 | 0.945 | 0.826 | 1.082 | 0.4136 | 0.752 | OK |
| `stagger_presser` | Appuis décalés dans l’axe du presseur | Passe vers l’avant | 1386 | 61 | 1.097 | 0.980 | 1.228 | 0.1085 | 0.4737 | OK |
| `stagger_presser` | Appuis décalés dans l’axe du presseur | Valeur créée | 1818 | 61 | -0.037 | -0.089 | 0.015 | 0.1596 | 0.5705 | OK |
| `approach_ball` | Vitesse vers le ballon | Conservation · CIES | 1832 | 61 | 0.992 | 0.862 | 1.142 | 0.9089 | 0.9425 | OK |
| `approach_ball` | Vitesse vers le ballon | Conservation · strict | 1832 | 61 | 0.987 | 0.865 | 1.125 | 0.8403 | 0.9001 | OK |
| `approach_ball` | Vitesse vers le ballon | Passe vers l’avant | 1386 | 61 | 0.833 | 0.731 | 0.948 | 0.005655 | 0.09897 | OK |
| `approach_ball` | Vitesse vers le ballon | Valeur créée | 1818 | 61 | -0.053 | -0.091 | -0.016 | 0.005343 | 0.09897 | OK |
| `decel` | Freinage à l’approche de la réception | Conservation · CIES | 1832 | 61 | 1.068 | 0.961 | 1.187 | 0.22 | 0.5705 | OK |
| `decel` | Freinage à l’approche de la réception | Conservation · strict | 1832 | 61 | 1.072 | 0.962 | 1.194 | 0.2087 | 0.5705 | OK |
| `decel` | Freinage à l’approche de la réception | Passe vers l’avant | 1386 | 61 | 1.083 | 0.948 | 1.237 | 0.2392 | 0.5875 | OK |
| `decel` | Freinage à l’approche de la réception | Valeur créée | 1818 | 61 | -0.031 | -0.079 | 0.018 | 0.2178 | 0.5705 | OK |
| `speed_pre` | Vitesse avant la réception | Conservation · CIES | 1832 | 61 | 0.970 | 0.851 | 1.107 | 0.6545 | 0.8485 | OK |
| `speed_pre` | Vitesse avant la réception | Conservation · strict | 1832 | 61 | 0.960 | 0.831 | 1.108 | 0.5747 | 0.8127 | OK |
| `speed_pre` | Vitesse avant la réception | Passe vers l’avant | 1386 | 61 | 0.739 | 0.654 | 0.837 | 1.623e-06 | 0.000195 | OK |
| `speed_pre` | Vitesse avant la réception | Valeur créée | 1818 | 61 | -0.020 | -0.070 | 0.030 | 0.4362 | 0.7616 | OK |
| `head_body_offset` | Orientation de la tête par rapport au bassin | Conservation · CIES | 1831 | 61 | 1.018 | 0.889 | 1.166 | 0.7925 | 0.8916 | OK |
| `head_body_offset` | Orientation de la tête par rapport au bassin | Conservation · strict | 1831 | 61 | 1.002 | 0.884 | 1.136 | 0.9711 | 0.9852 | OK |
| `head_body_offset` | Orientation de la tête par rapport au bassin | Passe vers l’avant | 1386 | 61 | 0.918 | 0.801 | 1.051 | 0.2151 | 0.5705 | OK |
| `head_body_offset` | Orientation de la tête par rapport au bassin | Valeur créée | 1817 | 61 | 0.016 | -0.078 | 0.110 | 0.7383 | 0.8679 | OK |
| `touch_dist` | Distance ballon–pied après le contrôle | Conservation · CIES | 1401 | 61 | 0.884 | 0.751 | 1.041 | 0.1386 | 0.5244 | OK |
| `touch_dist` | Distance ballon–pied après le contrôle | Conservation · strict | 1401 | 61 | 0.913 | 0.801 | 1.041 | 0.1739 | 0.5705 | OK |
| `touch_dist` | Distance ballon–pied après le contrôle | Passe vers l’avant | 1075 | 61 | 0.946 | 0.822 | 1.089 | 0.4405 | 0.7616 | OK |
| `touch_dist` | Distance ballon–pied après le contrôle | Valeur créée | 1391 | 61 | 0.037 | -0.042 | 0.116 | 0.3582 | 0.7263 | OK |
| `ball_toward_presser` | Ballon placé côté presseur | Conservation · CIES | 1401 | 61 | 1.045 | 0.898 | 1.217 | 0.5686 | 0.8127 | OK |
| `ball_toward_presser` | Ballon placé côté presseur | Conservation · strict | 1401 | 61 | 1.042 | 0.917 | 1.184 | 0.5305 | 0.8127 | OK |
| `ball_toward_presser` | Ballon placé côté presseur | Passe vers l’avant | 1075 | 61 | 1.108 | 0.983 | 1.248 | 0.09319 | 0.466 | OK |
| `ball_toward_presser` | Ballon placé côté presseur | Valeur créée | 1391 | 61 | 0.055 | -0.016 | 0.126 | 0.1294 | 0.5175 | OK |
