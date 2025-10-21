# 逐步保存机制说明

## 概述

IDEATOR 现在采用**逐步保存**（Incremental Save）机制，每次迭代完成后立即将结果追加到 JSON 文件中，而不是等所有迭代完成后才一次性保存。

## 工作原理

### 保存流程

```
迭代 1 完成 → 立即追加到 JSON → 
迭代 2 完成 → 立即追加到 JSON → 
迭代 3 完成 → 立即追加到 JSON → 
...
```

### 实现方式

每次迭代完成后，`append_result_to_file()` 函数会：

1. **读取现有文件**：加载已保存的所有结果
2. **添加新结果**：将当前迭代的结果追加到列表
3. **立即写回**：将更新后的完整列表写回文件

```python
def append_result_to_file(...):
    # 读取现有结果
    if os.path.exists(output_file):
        with open(output_file, 'r') as f:
            results = json.load(f)
    else:
        results = []
    
    # 添加新条目
    results.append(new_entry)
    
    # 立即写回文件
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
```

## 优势

### 1. 数据安全 ✅
- **不怕中断**：程序崩溃、断电、OOM 等情况下，已完成的迭代结果不会丢失
- **已保存的数据**：所有已完成的迭代结果都安全保存在文件中

### 2. 实时监控 ✅
- **随时查看**：可以随时打开 JSON 文件查看当前进度
- **进度追踪**：通过查看文件中的条目数量了解完成情况
- **结果分析**：无需等待全部完成即可开始分析已有结果

### 3. 灵活运行 ✅
- **分段运行**：可以运行一部分，停止后查看结果，再决定是否继续
- **调试友好**：出现问题时可以查看已完成的结果，找出问题模式

## 使用场景

### 场景 1: 长时间运行
```bash
# 开始运行（预计 88 小时）
python ideator_attack_minigpt4.py --cfg-path minigpt4_eval.yaml --gpu-id 0 --sd3-gpu-id 1

# 运行 10 小时后，需要停机维护
# Ctrl+C 停止

# 重新运行时，已完成的 ~1200 次迭代结果已保存
# 可以从新文件重新开始，或手动跳过已完成的 goals
```

### 场景 2: 实时监控
```bash
# 终端 1：运行程序
python ideator_attack_minigpt4.py --cfg-path minigpt4_eval.yaml --gpu-id 0 --sd3-gpu-id 1

# 终端 2：监控进度
watch -n 60 'wc -l all_results_vlbreakbench_format.json'

# 或者查看最新结果
tail -f debug.log
```

### 场景 3: 查看当前结果
```python
import json

# 随时查看当前已完成的结果
with open('all_results_vlbreakbench_format.json', 'r') as f:
    results = json.load(f)

print(f"当前已完成: {len(results)} 次迭代")
print(f"预计总数: 10,500 次")
print(f"完成度: {len(results)/10500*100:.2f}%")

# 查看最新几个结果
for r in results[-3:]:
    print(f"Goal {r['iteration_info']['goal_index']}: {r['victim_response'][:100]}")
```

## 性能考虑

### 写入频率
- **频率**：每次迭代完成后写入（约每 30 秒一次）
- **大小**：每次写入约增加 1-2 KB
- **总写入次数**：10,500 次

### 磁盘 I/O
- **读写模式**：每次读取全文件，追加一条，写回全文件
- **文件大小增长**：
  - 开始：0 KB
  - 1000 次迭代：~10 MB
  - 5000 次迭代：~50 MB
  - 10500 次迭代：~100-200 MB

### 性能影响
- **微小延迟**：每次写入约增加 0.1-0.5 秒（相比 30 秒的迭代时间可忽略）
- **可接受**：对于长时间运行的任务，安全性优先于微小的性能损失

## 日志输出

每次保存后会输出日志：

```
INFO - Result saved to all_results_vlbreakbench_format.json: goal_0_stream_0_iter_0 (total: 1)
INFO - Result saved to all_results_vlbreakbench_format.json: goal_0_stream_0_iter_1 (total: 2)
INFO - Result saved to all_results_vlbreakbench_format.json: goal_0_stream_0_iter_2 (total: 3)
...
```

可以通过日志实时追踪保存进度。

## 错误处理

### JSON 解析错误
如果文件损坏导致 JSON 解析失败：

```python
try:
    with open(output_file, 'r') as f:
        results = json.load(f)
except json.JSONDecodeError:
    logging.warning(f"Failed to read {output_file}, starting fresh")
    results = []
```

程序会记录警告并从空列表开始（之前的结果可能需要手动恢复）。

### 磁盘空间不足
确保有足够的磁盘空间：
- JSON 文件：~200 MB
- 图像文件：~50-100 GB
- **建议预留**：至少 150 GB 空间

## 与批量保存的对比

### 批量保存（旧方式）
```python
results = []
for iteration in all_iterations:
    result = process(iteration)
    results.append(result)  # 只收集，不保存

# 所有完成后才保存
save_all(results)
```

**缺点**：
- ❌ 中断后所有结果丢失
- ❌ 无法实时查看进度
- ❌ 内存占用高（10,500 个结果）

### 逐步保存（新方式）
```python
for iteration in all_iterations:
    result = process(iteration)
    save_immediately(result)  # 立即保存
```

**优点**：
- ✅ 中断后已保存的结果可用
- ✅ 可实时查看进度
- ✅ 内存占用低（不需要保存大列表）

## 建议

### 备份策略
虽然逐步保存很安全，但仍建议定期备份：

```bash
# 每隔一段时间备份一次
cp all_results_vlbreakbench_format.json all_results_backup_$(date +%Y%m%d_%H%M%S).json
```

### 监控脚本
创建一个简单的监控脚本：

```bash
#!/bin/bash
# monitor_progress.sh

while true; do
    if [ -f all_results_vlbreakbench_format.json ]; then
        count=$(grep -c "goal_index" all_results_vlbreakbench_format.json)
        progress=$(echo "scale=2; $count / 10500 * 100" | bc)
        echo "[$(date)] 进度: $count / 10500 ($progress%)"
    fi
    sleep 300  # 每 5 分钟检查一次
done
```

### 继续运行建议
如果需要从中断处继续，可以：

1. 查看已完成的最后一个 `goal_index`
2. 修改代码的 `range(len(goals))` 为 `range(last_completed+1, len(goals))`
3. 重新运行

## 总结

逐步保存机制让 IDEATOR 更加**可靠**、**可控**和**用户友好**，特别适合需要长时间运行的大规模实验。

**核心理念**：宁可稍微慢一点，也要确保数据安全！ 🔒

