import pandas as pd
import numpy as np
import os

# ================= 配置区域 =================
INPUT_FILE = '../results/simulation_ab_raw.csv'
OUTPUT_FILE = '../results/simulation_final_smooth.csv'
ALPHA = 0.5  # 平滑系数 (0~1)。越小越平滑，越大越灵敏。0.5 是一个很好的平衡点。
# ===========================================

def apply_smoothing(df, alpha=0.5):
    """
    对每个选手的 Est_Vote_Share 进行指数平滑。
    Uncertainty_Std 也进行平滑，避免置信区间忽大忽小。
    """
    df_sorted = df.sort_values(by=['Season', 'Contestant', 'Week'])
    
    # 结果容器
    smoothed_results = []
    
    # 按赛季和选手分组处理
    for (season, contestant), group in df_sorted.groupby(['Season', 'Contestant']):
        # 使用 Pandas 的 ewm 方法
        # adjust=False 表示采用递归公式: y_t = alpha * x_t + (1-alpha) * y_{t-1}
        smooth_votes = group['Est_Vote_Share'].ewm(alpha=alpha, adjust=False).mean()
        smooth_std = group['Uncertainty_Std'].ewm(alpha=alpha, adjust=False).mean()
        
        # 将平滑后的数据覆盖回原数据（或者作为新列）
        group = group.copy()
        group['Est_Vote_Share_Raw'] = group['Est_Vote_Share'] # 保留原始值对比
        group['Est_Vote_Share_Smooth'] = smooth_votes
        group['Uncertainty_Std_Smooth'] = smooth_std
        
        # 重新计算置信区间 (基于平滑后的均值和方差)
        group['CI_Lower_Smooth'] = np.maximum(0, group['Est_Vote_Share_Smooth'] - 1.96 * group['Uncertainty_Std_Smooth'])
        group['CI_Upper_Smooth'] = group['Est_Vote_Share_Smooth'] + 1.96 * group['Uncertainty_Std_Smooth']
        
        smoothed_results.append(group)
        
    return pd.concat(smoothed_results)

if __name__ == "__main__":
    # 路径处理
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_path = os.path.join(base_dir, INPUT_FILE)
    output_path = os.path.join(base_dir, OUTPUT_FILE)
    
    print(f"正在读取原始数据: {input_path}...")
    df = pd.read_csv(input_path)
    
    print("正在应用 EWMA 动态平滑 (Step E)...")
    df_final = apply_smoothing(df, ALPHA)
    
    # 保存
    df_final.to_csv(output_path, index=False)
    print(f"平滑完成！最终结果已保存至: {output_path}")
    print("\n前5行预览:")
    print(df_final[['Season', 'Week', 'Contestant', 'Est_Vote_Share_Raw', 'Est_Vote_Share_Smooth']].head())