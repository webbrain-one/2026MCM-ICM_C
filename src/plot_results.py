import pandas as pd
import matplotlib.pyplot as plt
import os
import matplotlib.cm as cm
import numpy as np

# ================= 配置 =================
# 自动定位当前脚本所在目录，防止路径错误
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(BASE_DIR, '../results/simulation_final_smooth.csv')
FIG_DIR = os.path.join(BASE_DIR, '../figures')
SEASONS_TO_PLOT = [1, 2, 19, 27] 
# =======================================

def plot_season_journey(df, season, save_dir):
    """画出某赛季所有选手的票数演变图 (纯 Matplotlib 版)"""
    data = df[df['Season'] == season]
    
    # 设置图表大小
    plt.figure(figsize=(12, 8))
    #以此模拟 seaborn 的 whitegrid 风格
    plt.grid(True, linestyle='--', alpha=0.6)
    
    contestants = data['Contestant'].unique()
    
    # 生成颜色盘 (使用 Tab20 颜色，足以区分多人)
    colors = cm.tab20(np.linspace(0, 1, len(contestants)))
    
    for i, person in enumerate(contestants):
        person_data = data[data['Contestant'] == person]
        
        # 1. 画平滑后的均值线
        plt.plot(person_data['Week'], person_data['Est_Vote_Share_Smooth'], 
                 label=person, color=colors[i], linewidth=2.5, marker='o', markersize=4)
        
        # 2. 画置信区间 (Shadow)
        plt.fill_between(person_data['Week'], 
                         person_data['CI_Lower_Smooth'], 
                         person_data['CI_Upper_Smooth'], 
                         color=colors[i], alpha=0.1)
        
        # 3. 标记淘汰点 (红叉)
        elim_week = person_data[person_data['Real_Status'] == 'Eliminated']
        if not elim_week.empty:
            plt.scatter(elim_week['Week'], elim_week['Est_Vote_Share_Smooth'], 
                        color='red', s=100, zorder=5, marker='x')

    plt.title(f'Season {season}: Fan Vote Evolution (Estimated)', fontsize=16, fontweight='bold')
    plt.xlabel('Week', fontsize=12)
    plt.ylabel('Estimated Fan Vote Share (0-1)', fontsize=12)
    
    # 图例放在外侧，防止遮挡曲线
    plt.legend(bbox_to_anchor=(1.01, 1), loc='upper left', title='Contestants', borderaxespad=0.)
    plt.ylim(0, 1.0)
    plt.tight_layout()
    
    # 保存图片
    os.makedirs(save_dir, exist_ok=True)
    save_path = os.path.join(save_dir, f'season_{season}_trends.png')
    plt.savefig(save_path, dpi=300)
    print(f"Saved: {save_path}")
    plt.close()

if __name__ == "__main__":
    print(f"读取数据: {INPUT_FILE}")
    if not os.path.exists(INPUT_FILE):
        print("错误：找不到数据文件！请检查路径。")
    else:
        df = pd.read_csv(INPUT_FILE)
        
        print("开始绘图...")
        for s in SEASONS_TO_PLOT:
            if s in df['Season'].values:
                plot_season_journey(df, s, FIG_DIR)
            else:
                print(f"警告: 数据中没有 Season {s}")
                
        print("\n绘图完成！请去 figures 文件夹查看。")