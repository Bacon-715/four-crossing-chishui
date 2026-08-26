<template>
  <footer class="app-footer">
    <div class="footer-content">
      <div class="footer-section">
        <div class="footer-title">四渡赤水档案证据约束型知识图谱</div>
        <div class="footer-desc">
          基于原始档案的历史决策推演系统，所有结论均可追溯至档案原文。
        </div>
      </div>

      <div class="footer-section">
        <div class="footer-title">史料等级说明</div>
        <div class="grade-list">
          <div class="grade-info">
            <span class="grade-badge grade-A">A</span>
            <span>原始档案（权重1.0）</span>
          </div>
          <div class="grade-info">
            <span class="grade-badge grade-B">B</span>
            <span>官方汇编（权重0.9）</span>
          </div>
          <div class="grade-info">
            <span class="grade-badge grade-C">C</span>
            <span>当事人日记（权重0.8）</span>
          </div>
          <div class="grade-info">
            <span class="grade-badge grade-D">D</span>
            <span>回忆录（权重0.6）</span>
          </div>
          <div class="grade-info">
            <span class="grade-badge grade-E">E</span>
            <span>二手研究（权重0.4）</span>
          </div>
        </div>
      </div>

      <div class="footer-section">
        <div class="footer-title">参考资料</div>
        <div class="reference-list">
          <a href="https://www.sdcs1935.com/" target="_blank" class="reference-link">
            四渡赤水纪念馆
          </a>
          <a href="https://www.zhudeguli.com/" target="_blank" class="reference-link">
            朱德故里景区
          </a>
          <a href="https://www.dswxyjy.org.cn/" target="_blank" class="reference-link">
            中央党史和文献研究院
          </a>
        </div>
      </div>
    </div>

    <div class="footer-bottom">
      <div class="footer-copyright">
        © 2026 四渡赤水知识图谱项目 | 档案证据约束型历史研究系统
      </div>
      <div class="footer-note">
        ⚠️ 本系统推演结果属于历史模拟，并非真实历史事实
      </div>
    </div>
  </footer>
</template>

<style scoped>
.app-footer {
  background: var(--bg-dark);
  color: var(--text-inverse);
  padding: var(--space-lg) var(--space-md);
}

.footer-content {
  max-width: 1200px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: var(--space-xl);
  padding-bottom: var(--space-lg);
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.footer-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.footer-title {
  font-family: var(--font-serif);
  font-size: var(--text-base);
  font-weight: 600;
  color: var(--accent-gold);
}

.footer-desc {
  font-size: var(--text-sm);
  color: rgba(255, 255, 255, 0.7);
  line-height: var(--leading-relaxed);
}

.grade-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.grade-info {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-size: var(--text-sm);
  color: rgba(255, 255, 255, 0.7);
}

.grade-badge {
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 700;
  color: white;
}

.grade-badge.grade-A { background: var(--grade-a); }
.grade-badge.grade-B { background: var(--grade-b); }
.grade-badge.grade-C { background: var(--grade-c); }
.grade-badge.grade-D { background: var(--grade-d); }
.grade-badge.grade-E { background: var(--grade-e); }

.reference-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.reference-link {
  font-size: var(--text-sm);
  color: rgba(255, 255, 255, 0.7);
  text-decoration: none;
  transition: color var(--transition-fast);
}

.reference-link:hover {
  color: var(--accent-gold);
}

.footer-bottom {
  max-width: 1200px;
  margin: 0 auto;
  padding-top: var(--space-lg);
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-md);
}

.footer-copyright {
  font-size: var(--text-sm);
  color: rgba(255, 255, 255, 0.5);
}

.footer-note {
  font-size: var(--text-sm);
  color: var(--warning);
}
</style>
