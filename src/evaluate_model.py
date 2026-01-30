import pandas as pd
import numpy as np
import os

# ================= 配置 =================
# 自动定位路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 输入：平滑后的预测数据
PRED_FILE = os.path.join(BASE_DIR, '../results/simulation_final_smooth.csv')
# 输入：原始清洗数据 (用于获取评委分和真实淘汰结果)
CLEAN_FILE = os.path.join(BASE_DIR, '../data/cleaned_data.csv')
# 输出：评估报告
REPORT_FILE = os.path.join(BASE_DIR, '../results/model_evaluation_report.csv')
# =======================================

def get_rank_min(vector):
    """手写排名函数 (Min Rank), 避免依赖 scipy"""
    arr = np.array(vector)
    # 越小越好 -> 排名越前
    # 这里的 vector 通常是负的分数 (分数越高->负值越小->rank越小/靠前)
    ranks = []
    for x in arr:
        # 统计有多少个元素比当前元素更小 (即分数更高)
        rank = np.sum(arr < x) + 1
        ranks.append(rank)
    return np.array(ranks)

def evaluate_accuracy():
    print(f"读取预测数据: {PRED_FILE}")
    df_pred = pd.read_csv(PRED_FILE)
    print(f"读取真实数据: {CLEAN_FILE}")
    df_clean = pd.read_csv(CLEAN_FILE)
    
    # 1. 准备验证集 (需要每一步的评委分)
    # 我们需要把 clean data 里的评委分提取出来，拼接到 pred data 上
    print("正在合并数据...")
    
    # 辅助函数：提取某行某周的评委均分
    def get_judge_avg(row, w):
        scores = []
        for j in range(1, 5):
            col = f'week{w}_judge{j}_score'
            if col in row and pd.notna(row[col]):
                scores.append(row[col])
        return np.mean(scores) if scores else np.nan

    # 构建评委分查找表
    judge_map = {} # (Season, Week, Contestant) -> Judge_Avg
    for _, row in df_clean.iterrows():
        s = row['season']
        c = row['celebrity_name']
        for w in range(1, 12):
            val = get_judge_avg(row, w)
            if pd.notna(val):
                judge_map[(s, w, c)] = val
                
    # 将评委分映射到预测表
    df_pred['Judge_Avg'] = df_pred.apply(lambda x: judge_map.get((x['Season'], x['Week'], x['Contestant']), np.nan), axis=1)
    
    # 2. 逐周回测
    validation_log = []
    
    # 按赛季和周分组
    grouped = df_pred.groupby(['Season', 'Week'])
    
    total_eliminations = 0
    correct_predictions = 0
    
    print("开始回测每一周的淘汰结果...")
    
    for (season, week), group in grouped:
        # 1. 找出真实淘汰者 (Ground Truth)
        real_elim = group[group['Real_Status'] == 'Eliminated']
        
        if real_elim.empty:
            continue # 本周无人淘汰，跳过验证
            
        real_loser_name = real_elim.iloc[0]['Contestant']
        total_eliminations += 1
        
        # 2. 模拟比赛判决
        contestants = group['Contestant'].values
        judge_avgs = group['Judge_Avg'].values
        # 关键：使用模型预测的平滑票数
        fan_shares = group['Est_Vote_Share_Smooth'].values 
        
        # 确保数据完整
        if np.isnan(judge_avgs).any():
            continue 

        candidates = []
        
        # 规则分支
        if (season <= 2) or (season >= 28):
            # Rank Rule
            # 分数高 -> 负值小 -> rank小(1)
            j_ranks = get_rank_min(-judge_avgs)
            f_ranks = get_rank_min(-fan_shares)
            total_score = j_ranks + f_ranks
            
            # Rank Sum 最大者被淘汰
            worst_score = np.max(total_score)
            candidates = contestants[total_score == worst_score]
            
        else:
            # Percent Rule
            j_sum = np.sum(judge_avgs)
            if j_sum == 0: j_pct = np.zeros_like(judge_avgs)
            else: j_pct = (judge_avgs / j_sum) * 100
            
            f_pct = fan_shares * 100
            total_score = j_pct + f_pct
            
            # Total Score 最小者被淘汰
            worst_score = np.min(total_score)
            candidates = contestants[total_score == worst_score]
            
        # 3. 判定是否准确
        # 只要真实淘汰者在“可能被淘汰的名单”里（考虑到并列），就算预测正确
        is_correct = real_loser_name in candidates
        
        if is_correct:
            correct_predictions += 1
            
        validation_log.append({
            'Season': season,
            'Week': week,
            'Real_Loser': real_loser_name,
            'Predicted_Losers': "; ".join(candidates),
            'Is_Correct': is_correct,
            'Model_Certainty': group['Uncertainty_Std_Smooth'].mean()
        })
        
    # 3. 输出报告
    accuracy = correct_predictions / total_eliminations if total_eliminations > 0 else 0
    print("\n" + "="*40)
    print(f"MODEL EVALUATION REPORT")
    print("="*40)
    print(f"Total Elimination Weeks: {total_eliminations}")
    print(f"Correct Predictions:     {correct_predictions}")
    print(f"ACCURACY (Consistency):  {accuracy:.2%}")
    print("="*40)
    
    # 保存详细日志
    pd.DataFrame(validation_log).to_csv(REPORT_FILE, index=False)
    print(f"详细验证日志已保存至: {REPORT_FILE}")
    print("(你可以打开这个 CSV 看看哪些周预测错了，用于论文分析)")

if __name__ == "__main__":
    evaluate_accuracy()