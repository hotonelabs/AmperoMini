# 純正エフェクトの C 移植

通常の差し替え対象 232 枠のうち 232 枠に C 版があり、0 枠が未移植です。
IR CAB は既存の C 実装を使います。SoundClone 15 枠は機器のキャプチャを扱う専用枠です。

| グループ | 移植済み | 対象 |
|---|---:|---:|
| NR | 2 | 2 |
| FX1 | 55 | 55 |
| FX2_DRV | 55 | 55 |
| AMP | 55 | 55 |
| EQ | 7 | 7 |
| FX3_MOD | 30 | 30 |
| DLY | 17 | 17 |
| REVB | 11 | 11 |

## ビルドで選ぶ

`Effects/selection.json` のグループごとの `replace` に必要な行を追加し、
`python Tools/effects/build_effects.py` を実行します。以下を丸ごと使うと移植済みの全枠を選択できます。
`effect.json` の `rewrite_of` で純正枠を指定するため、表示名、ノブ定義、プリセット ID は純正の設定を使います。
リポジトリの既定設定では純正バイナリを使います。

```json
{
  "AMP": {
    "replace": {
      "0": "custom:tweedlux_amp",
      "1": "custom:basemannorm_amp",
      "2": "custom:blacktwin_amp",
      "3": "custom:voxy30hwnorm_amp",
      "4": "custom:jazzclean_amp",
      "5": "custom:emperorclean_amp",
      "6": "custom:superstarclean_amp",
      "7": "custom:glacianclean_amp",
      "8": "custom:tweedprince_amp",
      "9": "custom:blackprince_amp",
      "10": "custom:basemanbright_amp",
      "11": "custom:voxy30hwtb_amp",
      "12": "custom:emperordrive_amp",
      "13": "custom:superstardrive_amp",
      "14": "custom:marshell45_amp",
      "15": "custom:marshell45plus_amp",
      "16": "custom:marshell45jump_amp",
      "17": "custom:marshell50_amp",
      "18": "custom:marshell50plus_amp",
      "19": "custom:marshell50jump",
      "20": "custom:hotkittydrive_amp",
      "21": "custom:messeiicplus1_amp",
      "22": "custom:messeiicplus2_amp",
      "23": "custom:messeiicplus3_amp",
      "24": "custom:soloist100crunch_amp",
      "25": "custom:marshell800_amp",
      "26": "custom:frymanb1_amp",
      "27": "custom:frymanb2_amp",
      "28": "custom:glaciandrive_amp",
      "29": "custom:marshell900_amp",
      "30": "custom:dizzlevhb_amp",
      "31": "custom:dizzlevhs_amp",
      "32": "custom:englesaga1_amp",
      "33": "custom:englesaga2_amp",
      "34": "custom:frymanhb_amp",
      "35": "custom:frymanhbplus_amp",
      "36": "custom:eddie51_amp",
      "37": "custom:soloist100lead_amp",
      "38": "custom:messeivlead1_amp",
      "39": "custom:messeivlead2_amp",
      "40": "custom:messeivlead3_amp",
      "41": "custom:tangeriner100_amp",
      "42": "custom:rectordualv_amp",
      "43": "custom:rectordualm_amp",
      "44": "custom:dizzlevhbplus_amp",
      "45": "custom:dizzlevhsplus_amp",
      "46": "custom:bogerxtredm_amp",
      "47": "custom:alchemypre_amp",
      "48": "custom:ampageclassic_amp",
      "49": "custom:ampagefilp_amp",
      "50": "custom:voxybass_amp",
      "51": "custom:messebass400_amp",
      "52": "custom:acousticpreamp1_amp",
      "53": "custom:acousticpreamp2_amp",
      "54": "custom:match30clean_amp"
    }
  },
  "FX3_MOD": {
    "replace": {
      "0": "custom:aozorachorus_fx3_mod",
      "1": "custom:grandchoruium_fx3_mod",
      "2": "custom:liquidc_fx3_mod",
      "3": "custom:choruiumb_fx3_mod",
      "4": "custom:detune_fx3_mod",
      "5": "custom:jetter_fx3_mod",
      "6": "custom:jetterb_fx3_mod",
      "7": "custom:jettern_fx3_mod",
      "8": "custom:tremjet_fx3_mod",
      "9": "custom:pulser_fx3_mod",
      "10": "custom:grandvibrato_fx3_mod",
      "11": "custom:shivert_fx3_mod",
      "12": "custom:phaser90_fx3_mod",
      "13": "custom:greenphaser_fx3_mod",
      "14": "custom:revolver_fx3_mod",
      "15": "custom:helicopter_fx3_mod",
      "16": "custom:customtrem_fx3_mod",
      "17": "custom:acousticrefiner_fx3_mod",
      "18": "custom:acsim_fx3_mod",
      "19": "custom:toucher_fx3_mod",
      "20": "custom:crier_fx3_mod",
      "21": "custom:cleanocta_fx3_mod",
      "22": "custom:harmony_fx3_mod",
      "23": "custom:teleline_fx3_mod",
      "24": "custom:satisfaction_fx3_mod",
      "25": "custom:pathfilter_fx3_mod",
      "26": "custom:bitkrusher_fx3_mod",
      "27": "custom:ringmod_fx3_mod",
      "28": "custom:sweller_fx3_mod",
      "29": "custom:classicps_fx3_mod"
    }
  },
  "FX1": {
    "replace": {
      "0": "custom:comprosso_fx1",
      "1": "custom:squeezer_fx1",
      "2": "custom:affinityboost_fx1",
      "3": "custom:fetbooster_fx1",
      "4": "custom:enhancer_fx1",
      "5": "custom:smartgate_fx1",
      "6": "custom:fastgate_fx1",
      "7": "custom:acsim_fx1",
      "8": "custom:toucher_fx1",
      "9": "custom:crier_fx1",
      "10": "custom:voxywah_fx1",
      "11": "custom:crywah_fx1",
      "12": "custom:basspress_fx1",
      "13": "custom:cleanocta_fx1",
      "14": "custom:harmony_fx1",
      "15": "custom:teleline_fx1",
      "16": "custom:satisfaction_fx1",
      "17": "custom:pathfilter_fx1",
      "18": "custom:bitkrusher_fx1",
      "19": "custom:ringmod_fx1",
      "20": "custom:classicps_fx1",
      "21": "custom:greendrive_fx1",
      "22": "custom:superdrive_fx1",
      "23": "custom:screamood_fx1",
      "24": "custom:zengarden_fx1",
      "25": "custom:bigpie_fx1",
      "26": "custom:facefuzz_fx1",
      "27": "custom:bendfuzz_fx1",
      "28": "custom:blacktail_fx1",
      "29": "custom:smoothdist_fx1",
      "30": "custom:governor_fx1",
      "31": "custom:crunchist_fx1",
      "32": "custom:basscrusher_fx1",
      "33": "custom:solidsteel_fx1",
      "34": "custom:magict_fx1",
      "35": "custom:bluesbutter_fx1",
      "36": "custom:drblues_fx1",
      "37": "custom:aozorachorus_fx1",
      "38": "custom:grandchoruium_fx1",
      "39": "custom:liquidc_fx1",
      "40": "custom:choruiumb_fx1",
      "41": "custom:detune_fx1",
      "42": "custom:jetter_fx1",
      "43": "custom:jetterb_fx1",
      "44": "custom:pulser_fx1",
      "45": "custom:grandvibrato_fx1",
      "46": "custom:phaser90_fx1",
      "47": "custom:greenphaser_fx1",
      "48": "custom:revolver_fx1",
      "49": "custom:helicopter_fx1",
      "50": "custom:customtrem_fx1",
      "51": "custom:sweller_fx1",
      "52": "custom:gatedboost_fx1",
      "53": "custom:pitchshift_fx1",
      "54": "custom:preciseattack_fx1"
    }
  },
  "FX2_DRV": {
    "replace": {
      "0": "custom:greendrive_fx2_drv",
      "1": "custom:superdrive_fx2_drv",
      "2": "custom:screamood_fx2_drv",
      "3": "custom:zengarden_fx2_drv",
      "4": "custom:bigpie_fx2_drv",
      "5": "custom:facefuzz_fx2_drv",
      "6": "custom:bendfuzz_fx2_drv",
      "7": "custom:blacktail_fx2_drv",
      "8": "custom:smoothdist_fx2_drv",
      "9": "custom:governor_fx2_drv",
      "10": "custom:crunchist_fx2_drv",
      "11": "custom:basscrusher_fx2_drv",
      "12": "custom:solidsteel_fx2_drv",
      "13": "custom:magict_fx2_drv",
      "14": "custom:bluesbutter_fx2_drv",
      "15": "custom:drblues_fx2_drv",
      "16": "custom:comprosso_fx2_drv",
      "17": "custom:squeezer_fx2_drv",
      "18": "custom:affinityboost_fx2_drv",
      "19": "custom:fetbooster_fx2_drv",
      "20": "custom:enhancer_fx2_drv",
      "21": "custom:smartgate_fx2_drv",
      "22": "custom:fastgate_fx2_drv",
      "23": "custom:acsim_fx2_drv",
      "24": "custom:toucher_fx2_drv",
      "25": "custom:crier_fx2_drv",
      "26": "custom:voxywah_fx2_drv",
      "27": "custom:crywah_fx2_drv",
      "28": "custom:basspress_fx2_drv",
      "29": "custom:cleanocta_fx2_drv",
      "30": "custom:harmony_fx2_drv",
      "31": "custom:teleline_fx2_drv",
      "32": "custom:satisfaction_fx2_drv",
      "33": "custom:pathfilter_fx2_drv",
      "34": "custom:bitkrusher_fx2_drv",
      "35": "custom:ringmod_fx2_drv",
      "36": "custom:classicps_fx2_drv",
      "37": "custom:aozorachorus_fx2_drv",
      "38": "custom:grandchoruium_fx2_drv",
      "39": "custom:liquidc_fx2_drv",
      "40": "custom:choruiumb_fx2_drv",
      "41": "custom:detune_fx2_drv",
      "42": "custom:jetter_fx2_drv",
      "43": "custom:jetterb_fx2_drv",
      "44": "custom:pulser_fx2_drv",
      "45": "custom:grandvibrato_fx2_drv",
      "46": "custom:phaser90_fx2_drv",
      "47": "custom:greenphaser_fx2_drv",
      "48": "custom:revolver_fx2_drv",
      "49": "custom:helicopter_fx2_drv",
      "50": "custom:customtrem_fx2_drv",
      "51": "custom:sweller_fx2_drv",
      "52": "custom:gatedboost_fx2_drv",
      "53": "custom:pitchshift_fx2_drv",
      "54": "custom:preciseattack_fx2_drv"
    }
  },
  "DLY": {
    "replace": {
      "0": "custom:sweetie",
      "1": "custom:recaller",
      "2": "custom:pure_eko",
      "3": "custom:analog_eko",
      "4": "custom:mag_eko",
      "5": "custom:tube_eko",
      "6": "custom:backmask",
      "7": "custom:ping_pong",
      "8": "custom:multi_eko",
      "9": "custom:slapback",
      "10": "custom:vintage_rack",
      "11": "custom:sweep_eko",
      "12": "custom:trem_eko",
      "13": "custom:lofi_eko",
      "14": "custom:ring_eko",
      "15": "custom:ekoverb_dly",
      "16": "custom:delay_2290_mod"
    }
  },
  "EQ": {
    "replace": {
      "0": "custom:guitareq1_eq",
      "1": "custom:guitareq2_eq",
      "2": "custom:basseq1_eq",
      "3": "custom:basseq2_eq",
      "4": "custom:paraeq_eq",
      "5": "custom:graphiceq_eq",
      "6": "custom:veq_eq"
    }
  },
  "REVB": {
    "replace": {
      "0": "custom:room_reverb",
      "1": "custom:hall_reverb",
      "2": "custom:church_reverb",
      "3": "custom:plate_reverb",
      "4": "custom:spring_reverb",
      "5": "custom:izumi_reverb",
      "6": "custom:northstar_reverb",
      "7": "custom:oceandeep_reverb",
      "8": "custom:sweetspace_reverb",
      "9": "custom:shimmer_reverb",
      "10": "custom:cloud_reverb"
    }
  },
  "NR": {
    "replace": {
      "0": "custom:smartgate_nr",
      "1": "custom:fastgate_nr"
    }
  }
}
```

## 検証

LLVM 19.1.7 と Unicorn で確認しました。テストは音声出力をバイト列にして比較します。
モデルに応じて、ノブの変更、タップテンポ、バイパス、テール、無音、再初期化を含みます。
実機動作と実時間性能は未計測です。新規移植では演算順序の維持を優先しました。

LofiEko の Trail を有効にしてバイパスすると、純正版の出力は呼び出し元の浮動小数点レジスタに依存します。
C 版は、初期値がゼロのエミュレータで測定した無音を出力します。実機でのこの経路の一致は未確認です。

```sh
python -m unittest discover -s Tools/tests
python Tools/effects/build_effects.py --check
```

生成された C ソースのアドレス注記は純正バイナリ内の対応箇所です。
C ソースを再生成するスクリプトは `Tools/effects/regenerate_*.py` にあります。
