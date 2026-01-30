# cleaning_log

- raw_file: 2026_MCM_Problem_C_Data.csv
- rows_cols_raw: 421 x 53
- rows_cols_clean: 421 x 53

## 规则记录

| 规则ID | 字段 | 检测逻辑 | 处理方式 | 影响行数 | 影响单元格 | 典型示例 |
|---|---|---|---|---:|---:|---|
| R1 | 文本字段(全部) | 首尾空格 | strip() 去除空格 | 2 | 2 | row 42 celebrity_name: 'Floyd Mayweather Jr. ' -> 'Floyd Mayweather Jr.' |
| R2 | 文本字段(全部) | 空字符串 | 转为 NaN | 0 | 0 | 无 |
| R3 | week*_judge*_score | 值=0 | 改为 NaN | 303 | 4671 | row 2 week4_judge1_score: 0 -> NaN |
| R4 | 数值字段(全部) | 无法解析为数值 | 强制转为 NaN | 0 | 0 | 无 |

## 典型实例(>=5)

- row 42 | Floyd Mayweather Jr. | celebrity_name: Floyd Mayweather Jr.  -> Floyd Mayweather Jr. | 理由: 去除首尾空格
- row 2 | Evander Holyfield | week4_judge1_score: 0 -> nan | 理由: 0分视为“未评分/未出场”
- row 2 | Evander Holyfield | week4_judge2_score: 0 -> nan | 理由: 0分视为“未评分/未出场”
- row 2 | Evander Holyfield | week4_judge3_score: 0 -> nan | 理由: 0分视为“未评分/未出场”
- row 2 | Evander Holyfield | week5_judge1_score: 0 -> nan | 理由: 0分视为“未评分/未出场”