<template>
  <div class="about-view">
    <section class="page-header">
      <div class="header-content">
        <h1 class="page-title">
          <span class="title-icon">ℹ️</span>
          关于系统
        </h1>
      </div>
    </section>

    <div class="about-container">
      <div class="about-section">
        <h2 class="section-title">系统简介</h2>
        <div class="section-content">
          <p>
            <strong>四渡赤水档案证据约束型知识图谱系统</strong>是一个基于历史档案证据约束的历史决策推演系统。
            系统核心理念是"Agent只能总结证据，不能创造史实"，所有系统结论均建立在原始档案基础上。
          </p>
          <p>
            通过知识图谱+RAG（检索增强生成）+规则引擎，系统实现<strong>可追溯、可验证、可信度量化</strong>的历史分析。
          </p>
        </div>
      </div>

      <div class="about-section">
        <h2 class="section-title">核心特性</h2>
        <div class="feature-grid">
          <div class="feature-card">
            <div class="feature-icon">📜</div>
            <h3 class="feature-title">档案证据约束</h3>
            <p class="feature-desc">所有结论必须可追溯到原始档案</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon">📊</div>
            <h3 class="feature-title">史料可信度体系</h3>
            <p class="feature-desc">A-E五级分级，结论显示综合可信度</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon">🔗</div>
            <h3 class="feature-title">三级追溯机制</h3>
            <p class="feature-desc">结论→证据→档案原文</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon">🔀</div>
            <h3 class="feature-title">五元组知识图谱</h3>
            <p class="feature-desc">Entity+Relation+Evidence+Confidence</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon">⚡</div>
            <h3 class="feature-title">冲突史料机制</h3>
            <p class="feature-desc">多方观点并列，不给唯一答案</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon">🔮</div>
            <h3 class="feature-title">决策推演算法</h3>
            <p class="feature-desc">多因素加权评分，结果分级显示</p>
          </div>
        </div>
      </div>

      <div class="about-section">
        <h2 class="section-title">史料等级说明</h2>
        <div class="grade-table">
          <div class="grade-header">
            <span>等级</span>
            <span>来源类型</span>
            <span>权重</span>
            <span>说明</span>
          </div>
          <div class="grade-row">
            <span class="grade-badge grade-A">A级</span>
            <span>原始档案</span>
            <span>1.0</span>
            <span>多源印证的最高可信度</span>
          </div>
          <div class="grade-row">
            <span class="grade-badge grade-B">B级</span>
            <span>官方电报汇编</span>
            <span>0.9</span>
            <span>机构发布的权威文献</span>
          </div>
          <div class="grade-row">
            <span class="grade-badge grade-C">C级</span>
            <span>当事人日记</span>
            <span>0.8</span>
            <span>一手个人记录</span>
          </div>
          <div class="grade-row">
            <span class="grade-badge grade-D">D级</span>
            <span>回忆录</span>
            <span>0.6</span>
            <span>事后的记忆整理</span>
          </div>
          <div class="grade-row">
            <span class="grade-badge grade-E">E级</span>
            <span>二手研究</span>
            <span>0.4</span>
            <span>学者的分析推断</span>
          </div>
        </div>
      </div>

      <div class="about-section">
        <h2 class="section-title">技术栈</h2>
        <div class="tech-grid">
          <div class="tech-category">
            <h3 class="tech-title">前端</h3>
            <ul class="tech-list">
              <li>Vue 3 + Composition API</li>
              <li>Pinia 状态管理</li>
              <li>Leaflet 地图</li>
              <li>原生交互式时间轴</li>
              <li>SVG + Dagre 图谱可视化</li>
            </ul>
          </div>
          <div class="tech-category">
            <h3 class="tech-title">后端</h3>
            <ul class="tech-list">
              <li>FastAPI</li>
              <li>证据约束型问答 Agent</li>
              <li>SQLite 知识图谱</li>
              <li>ChromaDB 向量检索</li>
              <li>SQLite 会话与推演状态库</li>
            </ul>
          </div>
        </div>
      </div>

      <div class="about-section">
        <h2 class="section-title">参考资料</h2>
        <div class="reference-list">
          <div class="reference-item">
            <span class="ref-badge">A级</span>
            <div class="ref-content">
              <h4>《四渡赤水河的行动部署》</h4>
              <p>朱德电报，1935年3月20日</p>
            </div>
          </div>
          <div class="reference-item">
            <span class="ref-badge">A级</span>
            <div class="ref-content">
              <h4>《渡江作战计划》</h4>
              <p>中革军委，1935年1月20日</p>
            </div>
          </div>
          <div class="reference-item">
            <span class="ref-badge">B级</span>
            <div class="ref-content">
              <h4>《国民党军追堵红军长征档案史料选编》</h4>
              <p>中国第二历史档案馆，档案出版社1987年</p>
            </div>
          </div>
          <div class="reference-item">
            <span class="ref-badge">C级</span>
            <div class="ref-content">
              <h4>蒋介石日记</h4>
              <p>斯坦福大学胡佛研究所藏</p>
            </div>
          </div>
        </div>
      </div>

      <div class="about-section warning-section">
        <div class="warning-box">
          <span class="warning-icon">⚠️</span>
          <div class="warning-content">
            <h3>重要提示</h3>
            <p>
              本系统推演结果属于<strong>历史模拟</strong>，并非真实历史事实。
              所有基于规则引擎的推演结果仅供参考研究，不应作为历史结论的依据。
              系统的核心价值在于基于档案证据进行历史分析，帮助用户理解历史决策的背景和依据。
            </p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
</script>

<style scoped>
.about-view {
  padding: var(--space-lg);
  max-width: 1000px;
  margin: 0 auto;
}

.page-header {
  background: linear-gradient(135deg, var(--secondary-dark) 0%, var(--secondary) 100%);
  border-radius: var(--radius-lg);
  padding: var(--space-xl);
  margin-bottom: var(--space-lg);
  color: var(--text-inverse);
}

.page-title {
  font-family: var(--font-serif);
  font-size: var(--text-2xl);
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin: 0;
}

.about-container {
  display: flex;
  flex-direction: column;
  gap: var(--space-xl);
}

.about-section {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  padding: var(--space-xl);
  box-shadow: var(--shadow-card);
  border: 1px solid var(--border-light);
}

.section-title {
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  color: var(--text-primary);
  margin: 0 0 var(--space-lg) 0;
  padding-bottom: var(--space-sm);
  border-bottom: 2px solid var(--primary);
}

.section-content p {
  font-size: var(--text-base);
  line-height: var(--leading-relaxed);
  color: var(--text-secondary);
  margin: 0 0 var(--space-md) 0;
}

.section-content p:last-child {
  margin-bottom: 0;
}

/* 特性卡片 */
.feature-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: var(--space-lg);
}

.feature-card {
  padding: var(--space-lg);
  background: var(--bg-secondary);
  border-radius: var(--radius-lg);
  text-align: center;
}

.feature-icon {
  font-size: 48px;
  margin-bottom: var(--space-md);
}

.feature-title {
  font-family: var(--font-serif);
  font-size: var(--text-lg);
  color: var(--text-primary);
  margin: 0 0 var(--space-sm) 0;
}

.feature-desc {
  font-size: var(--text-sm);
  color: var(--text-secondary);
  margin: 0;
}

/* 等级表 */
.grade-table {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.grade-header,
.grade-row {
  display: grid;
  grid-template-columns: 80px 1fr 80px 1fr;
  gap: var(--space-md);
  padding: var(--space-md);
}

.grade-header {
  background: var(--bg-secondary);
  font-weight: 600;
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  color: var(--text-secondary);
}

.grade-row {
  background: var(--bg-card);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
}

.grade-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: var(--radius-sm);
  font-weight: 600;
  font-size: var(--text-xs);
  text-align: center;
}

.grade-badge.grade-A { background: var(--grade-a-bg); color: var(--grade-a); }
.grade-badge.grade-B { background: var(--grade-b-bg); color: var(--grade-b); }
.grade-badge.grade-C { background: var(--grade-c-bg); color: var(--grade-c); }
.grade-badge.grade-D { background: var(--grade-d-bg); color: var(--grade-d); }
.grade-badge.grade-E { background: var(--grade-e-bg); color: var(--grade-e); }

/* 技术栈 */
.tech-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-xl);
}

.tech-category {
  padding: var(--space-lg);
  background: var(--bg-secondary);
  border-radius: var(--radius-lg);
}

.tech-title {
  font-family: var(--font-serif);
  font-size: var(--text-lg);
  color: var(--primary);
  margin: 0 0 var(--space-md) 0;
}

.tech-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.tech-list li {
  padding: var(--space-sm) 0;
  border-bottom: 1px solid var(--border-light);
  font-size: var(--text-sm);
  color: var(--text-secondary);
}

.tech-list li:last-child {
  border-bottom: none;
}

/* 参考资料 */
.reference-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.reference-item {
  display: flex;
  gap: var(--space-md);
  padding: var(--space-md);
  background: var(--bg-secondary);
  border-radius: var(--radius-md);
}

.ref-badge {
  padding: var(--space-xs) var(--space-sm);
  background: var(--grade-a-bg);
  color: var(--grade-a);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 600;
  height: fit-content;
}

.ref-content h4 {
  font-family: var(--font-serif);
  font-size: var(--text-base);
  color: var(--text-primary);
  margin: 0 0 var(--space-xs) 0;
}

.ref-content p {
  font-size: var(--text-sm);
  color: var(--text-secondary);
  margin: 0;
}

/* 警告框 */
.warning-section {
  background: var(--warning-bg);
  border-color: var(--warning);
}

.warning-box {
  display: flex;
  gap: var(--space-md);
}

.warning-icon {
  font-size: 36px;
}

.warning-content h3 {
  font-family: var(--font-serif);
  color: var(--warning);
  margin: 0 0 var(--space-sm) 0;
}

.warning-content p {
  font-size: var(--text-sm);
  color: var(--text-primary);
  line-height: var(--leading-relaxed);
  margin: 0;
}

@media (max-width: 768px) {
  .grade-header,
  .grade-row {
    grid-template-columns: 1fr;
    gap: var(--space-xs);
  }

  .tech-grid {
    grid-template-columns: 1fr;
  }
}
</style>
