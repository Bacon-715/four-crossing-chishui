<template>
  <div class="archive-view">
    <section class="page-header">
      <div class="header-content">
        <h1 class="page-title">
          <span class="title-icon">📜</span>
          档案库
        </h1>
        <p class="page-desc">
          四渡赤水史料全集 | 点击档案标题可查看/下载全文
        </p>
      </div>
    </section>

    <div class="archive-container">
      <!-- 筛选栏 -->
      <div class="filter-bar">
        <div class="search-box">
          <input 
            type="text" 
            class="search-input"
            v-model="searchQuery"
            placeholder="搜索档案..."
          />
        </div>

        <div class="category-filters">
          <button 
            v-for="cat in categories"
            :key="cat.value"
            class="category-btn"
            :class="{ active: selectedCategory === cat.value }"
            @click="selectedCategory = cat.value"
          >
            {{ cat.label }}
          </button>
        </div>

        <div class="grade-filters">
          <span class="filter-label">史料等级:</span>
          <button 
            v-for="grade in ['A', 'B', 'C', 'D', 'E']"
            :key="grade"
            class="grade-filter-btn"
            :class="['grade-' + grade, { active: selectedGrade === grade }]"
            @click="selectedGrade = selectedGrade === grade ? 'all' : grade"
          >
            {{ grade }}级
          </button>
        </div>
      </div>

      <!-- 档案统计 -->
      <div class="archive-stats">
        <span>共 {{ filteredArchives.length }} 条档案</span>
        <span v-if="selectedCategory !== 'all'">分类: {{ getCategoryName(selectedCategory) }}</span>
      </div>

      <!-- 档案列表 -->
      <div class="archive-list">
        <div 
          v-for="archive in filteredArchives" 
          :key="archive.id"
          class="archive-card"
          :class="{ expanded: expandedId === archive.id }"
        >
          <div class="card-main" @click="toggleExpand(archive)">
            <div class="card-header">
              <span class="archive-id">{{ archive.id }}</span>
              <span class="grade-badge" :class="'grade-' + archive.grade">{{ archive.grade }}级</span>
              <span class="category-tag">{{ archive.category }}</span>
            </div>
            <h4 class="archive-title">{{ archive.title }}</h4>
            <p class="archive-desc">{{ archive.description }}</p>
            <div class="card-meta">
              <span class="meta-item">
                <span class="meta-icon">📅</span>
                {{ archive.date }}
              </span>
              <span class="meta-item">
                <span class="meta-icon">📍</span>
                {{ archive.source }}
              </span>
            </div>
          </div>

          <!-- 展开内容 -->
          <div class="card-expanded" v-if="expandedId === archive.id">
            <div class="expanded-content">
              <!-- Markdown内容 -->
              <div class="content-body" v-if="archive.content">
                <div class="content-text" v-html="renderMarkdown(archive.content)"></div>
              </div>

              <!-- PDF文件 -->
              <div class="content-pdf" v-else-if="archive.filePath">
                <div class="pdf-info">
                  <span class="pdf-icon">📄</span>
                  <span>PDF档案文件</span>
                </div>
                <div class="pdf-actions">
                  <a :href="archive.filePath" target="_blank" class="action-btn primary">
                    在浏览器中打开
                  </a>
                  <a :href="archive.filePath" download class="action-btn">
                    下载文件
                  </a>
                </div>
              </div>

              <!-- 外部链接 -->
              <div class="content-link" v-else-if="archive.externalUrl">
                <div class="link-info">
                  <span class="link-icon">🔗</span>
                  <span>在线资源</span>
                </div>
                <a :href="archive.externalUrl" target="_blank" class="action-btn primary">
                  访问原文 ↗
                </a>
              </div>

              <!-- 无内容提示 -->
              <div class="content-empty" v-else>
                <span>📋 内容整理中...</span>
              </div>
            </div>

            <!-- 关联信息 -->
            <div class="expanded-meta">
              <div class="related-events" v-if="archive.relatedEvents?.length">
                <span class="meta-label">关联事件:</span>
                <span 
                  v-for="event in archive.relatedEvents" 
                  :key="event"
                  class="related-tag event"
                >
                  {{ event }}
                </span>
              </div>
              <div class="related-persons" v-if="archive.relatedPersons?.length">
                <span class="meta-label">关联人物:</span>
                <span 
                  v-for="person in archive.relatedPersons" 
                  :key="person"
                  class="related-tag person"
                >
                  {{ person }}
                </span>
              </div>
            </div>

            <button class="collapse-btn" @click="expandedId = null">
              收起 ↑
            </button>
          </div>
        </div>

        <div class="empty-result" v-if="filteredArchives.length === 0">
          <div class="empty-icon">📭</div>
          <p>未找到匹配的档案</p>
        </div>
      </div>
    </div>

    <!-- 档案详情弹窗（备用） -->
    <div class="archive-modal" v-if="selectedArchive" @click.self="selectedArchive = null">
      <div class="modal-content">
        <div class="modal-header">
          <div>
            <span class="archive-id">{{ selectedArchive.id }}</span>
            <span class="grade-badge" :class="'grade-' + selectedArchive.grade">
              {{ selectedArchive.grade }}级
            </span>
          </div>
          <button class="close-btn" @click="selectedArchive = null">×</button>
        </div>
        <div class="modal-body" v-if="selectedArchive.content">
          <h3 class="modal-title">{{ selectedArchive.title }}</h3>
          <div class="original-text">
            <p>{{ selectedArchive.content }}</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { evidenceApi } from '@/api'
import { normalizeArchive } from '@/utils/archive'
import { escapeHtml } from '@/utils/html'

const searchQuery = ref('')
const selectedCategory = ref('all')
const selectedGrade = ref('all')
const selectedArchive = ref(null)
const expandedId = ref(null)

const categories = [
  { value: 'all', label: '全部' },
  { value: 'kmt', label: '国民党档案' },
  { value: 'rma', label: '红军电报' },
  { value: 'jiang', label: '蒋介石日记' },
  { value: 'memoir', label: '回忆录' },
  { value: 'research', label: '学术研究' },
  { value: 'museum', label: '纪念馆' }
]

// 档案数据 - 完整收录史料目录
const archives = ref([
  // ========== 1. 国民党追堵档案 (B级) ==========
  {
    id: 'B-KMT-001',
    title: '国民党军追堵红军长征档案史料选编（中央部分）上册',
    grade: 'B',
    category: '国民党档案',
    categoryValue: 'kmt',
    date: '1987年出版',
    source: '中国第二历史档案馆',
    description: '中国第二历史档案馆编选的国民党追堵红军的原始档案汇编，包含中央军、地方政府追堵部署的电报、命令、报告等。',
    filePath: '四渡赤水史料/1-国民党追堵档案/SSID-10383759_國民黨軍追堵紅軍長征檔案史料選編_（中央部分）上冊.pdf',
    relatedEvents: ['土城战役', '一渡赤水', '二渡赤水', '三渡赤水', '四渡赤水'],
    relatedPersons: ['蒋介石', '薛岳', '周浑元', '吴奇伟', '王家烈']
  },
  {
    id: 'B-KMT-002',
    title: '国民党军追堵红军长征档案史料选编（中央部分）下册',
    grade: 'B',
    category: '国民党档案',
    categoryValue: 'kmt',
    date: '1987年出版',
    source: '中国第二历史档案馆',
    description: '中国第二历史档案馆编选的国民党追堵红军的原始档案汇编下册，包含追堵部署、战役详报等。',
    filePath: '四渡赤水史料/1-国民党追堵档案/SSID-10383760_國民黨軍追堵紅軍長征檔案史料選編_（中央部分）下冊.pdf',
    relatedEvents: ['土城战役', '二渡赤水', '娄山关战役', '四渡赤水', '南渡乌江'],
    relatedPersons: ['蒋介石', '薛岳', '周浑元', '吴奇伟']
  },
  {
    id: 'B-KMT-003',
    title: '国民党军追堵红军长征档案史料选编 第2卷',
    grade: 'B',
    category: '国民党档案',
    categoryValue: 'kmt',
    date: '1987年出版',
    source: '中国第二历史档案馆',
    description: '中国第二历史档案馆编选的国民党追堵红军的原始档案史料选编第二卷。',
    filePath: '四渡赤水史料/1-国民党追堵档案/SSID-10005195_國民黨追堵紅軍長征檔案史料_2.pdf',
    relatedEvents: ['一渡赤水', '二渡赤水', '三渡赤水', '四渡赤水'],
    relatedPersons: ['蒋介石', '薛岳']
  },

  // ========== 2. 红军电报与文献 (A级) ==========
  {
    id: 'A-RMA-001',
    title: '朱德：四渡赤水河的行动部署（电报原文）',
    grade: 'A',
    category: '红军电报',
    categoryValue: 'rma',
    date: '1935年3月20日',
    source: '朱德故里景区官网 / 中央档案馆',
    description: '朱德下达四渡赤水的行动部署命令原文。命令各军团秘密、迅速、坚决出敌不备折而东向，限二十一日夜由二郎滩至林滩地段渡过赤水东岸。',
    content: `**原文：**

**（一）估计尾追我军之郭敌，将配合叙、蔺之川敌及毕节、赤水镇之滇敌等的截击，这使我西进不利。**

**（二）我野战军决秘密、迅速、坚决出敌不备折而东向，限二十一日夜由二郎滩至林滩地段渡过赤水东岸，寻求机动。**

**（三）各军团今（二十号）明两天行动应如下：**

1. 第五军团应以迟滞并吸引郭敌向古蔺前进争取渡河时间为目的，以两河口、大村、鱼洞沟、太平渡为后方交通线，明二十一日拒敌于大村以东至二十一晚，即速往鱼洞沟转移到太平渡，于二十二日上午继续渡河。
2. 九军团经核桃坝大路渡二郎滩。
3. 军委纵队经鱼洞沟渡九溪口。
4. 三军团经鱼岔、石夹口、走马坝渡太平渡。
5. 一军团经石夹口、走马坝渡林滩，在三军团未到前则以一部渡太平渡。

**（四）各军团于得令时即各派先遣部队带全部工兵、电台各赶到渡河点，各以其主力过河东岸向可能来敌方向警戒，并限于明二十一日十二时至十六时架好桥，各军团主力则限于明晚全部渡过东岸。**

**（五）为迷惑川、滇敌人起见，一军团主力在镇龙山应留个团，并派队逼近古蔺方向之敌游击，伪装我军主力西进。**

**（六）各军团渡完后各负责破毁桥梁，但太平渡桥梁须候交五军团使用和破毁。**`,
    relatedEvents: ['四渡赤水'],
    relatedPersons: ['朱德', '毛泽东', '林彪', '彭德怀', '罗炳辉']
  },
  {
    id: 'A-RMA-002',
    title: '关于我军南渡乌江执行新的机动给九军团的指示',
    grade: 'A',
    category: '红军电报',
    categoryValue: 'rma',
    date: '1935年3月28日',
    source: '中革军委',
    description: '关于红军南渡乌江及九军团佯动部署的命令。',
    content: `**原文：**

**（一）敌情另电告。**

**（二）我一、三军团明二十九日继续南下，争取控制乌江，执行新的机动。五军团在明十二时前在兴龙场钳制枫香坝敌人，以掩护南下。**

**（三）九军团明二十九日任务，仍照二十七日二十四时电令不变。但须在马鬃岭西北路上摆露天红标语，路侧放烟火扮炊烟，散消息，伪装我军主力将在此地区诱敌向北出击而消灭之的模样，以便我主力借此秘密迅速向南转移。**

**（四）军委明日到沙土。**`,
    relatedEvents: ['南渡乌江'],
    relatedPersons: ['朱德', '毛泽东', '罗炳辉']
  },
  {
    id: 'A-RMA-003',
    title: '关于我军决从贵阳、龙里间南进给一军团的指示',
    grade: 'A',
    category: '红军电报',
    categoryValue: 'rma',
    date: '1935年4月7日',
    source: '中革军委',
    description: '关于红军从贵阳、龙里间南进的指示命令。',
    content: `**原文：**

**（一）滇敌有到贵定并向羊场"进剿"讯。**

**（二）我野战军决从贵阳、龙里之间南进，望立即侦察由老巴乡、刘家庄转至洗马河、喇磅、隔水、高堡、龙里、麻若场及经观音山小路向王关、比孟场、鸡鸣堡的两条道路与其平行路和里程，准备一军团及军委纵队八号向此路前进。**

**（三）你们派往水尾、独木河、红岩河的警戎部队今七号晚可作准备架桥东渡姿势，并即作侧卫及后卫警戒，随一军团后卫前进。**

**（四）三军团先头师应准备明日三时出发，并有佯攻龙里之任务。**`,
    relatedEvents: ['南渡乌江'],
    relatedPersons: ['朱德', '毛泽东', '林彪']
  },
  {
    id: 'B-RMA-004',
    title: '毛泽东与四渡赤水战役的情报工作',
    grade: 'B',
    category: '红军电报',
    categoryValue: 'rma',
    date: '费侃如论文',
    source: '四渡赤水纪念馆',
    description: '费侃如论文，详述红军二局在四渡赤水期间的情报工作，包括破译国民党军密码的过程。',
    externalUrl: 'https://www.sdcs1935.com',
    relatedEvents: ['土城战役', '二渡赤水', '三渡赤水', '四渡赤水'],
    relatedPersons: ['毛泽东', '朱德', '曾希圣', '曹祥仁']
  },

  // ========== 3. 蒋介石日记与国方视角 (C/B级) ==========
  {
    id: 'C-JIANG-001',
    title: '蒋介石日记视角下的四渡赤水：一生用兵之耻',
    grade: 'C',
    category: '蒋介石日记',
    categoryValue: 'jiang',
    date: '1935年',
    source: '黄道炫论文 / 斯坦福大学胡佛研究所藏蒋介石日记',
    description: '根据蒋介石日记及国民党方面相关资料，呈现红军四渡赤水时对手方的所思所为。含大量日记摘录。',
    content: `**蒋介石日记摘录——土城战后：**
"匪向西窜，受川军此次土城之打击，则其愈西愈死矣。"

**蒋介石日记摘录——二渡前：**
"匪情迫其窜入川西蛮地，陷于绝境"
"朱匪被滇军堵围或已解决也"

**蒋介石日记摘录——红军东返：**
"朱匪被滇军截击，向东回窜，颇可顾虑"
"朱匪果东窜，川湘鄂边区吃紧"

**蒋介石日记摘录——鲁班场战后：**
"伏兵之重要而周浑元之不足教也，如此包围网中之匪，而周放弃谭厂与仁怀，纵其西窜，痛心极矣。"

**蒋介石日记摘录——四渡后：**
"匪向桐梓，抑向仁怀乎。"
"匪似仍谋击破中央部队。"

**蒋介石的检讨：**
"我们有这许多军队来围剿，却任他东逃西窜，好像和我们军队玩弄一般，这实在是我们最可耻的事情！……将来战史上评论起来，这就是我们最大的失败！"

**蒋介石日记最终评价——一生用兵之耻：**
"我军各部迟滞呆笨，被其玩弄欺诈，殊为一生用兵莫大之耻辱。"`,
    relatedEvents: ['土城战役', '二渡赤水', '三渡赤水', '四渡赤水', '南渡乌江'],
    relatedPersons: ['蒋介石', '薛岳', '周浑元', '吴奇伟', '毛泽东', '朱德']
  },

  // ========== 4. 回忆录与亲历记 (D级) ==========
  {
    id: 'D-MEM-001',
    title: '1935年1月19日：四渡赤水出奇兵',
    grade: 'D',
    category: '回忆录',
    categoryValue: 'memoir',
    date: '亲历者记述',
    source: '辛亥革命网 / 《大长征》',
    description: '四渡赤水出奇兵的亲历者记述，含苟坝会议、土城战役等详细史料。',
    content: `**基本情况**

- 作战时间：1935年1月19日至1935年5月9日
- 作战地区：贵州省和四川、云南省交界地区
- 参战部队：红一方面军；国民党军周浑元、吴奇伟两部8个师，湘军3个师，滇军3个旅，川军12个旅，桂军3个师，黔军3个师
- 作战结果：共歼敌1.8万余人，俘敌3600余人。摆脱了敌人的围追堵截

**战役经过**

### 一渡赤水

1935年1月19日起，红1、3、5、9军团分三路先后从遵义、桐梓、松坎地区出发，向土城、赤水前进。

- 24日，先头部队红1军团击溃黔军的抵抗，攻占土城
- 26日，红1军团在黄陂洞、复兴场遭遇川军章安平旅、达凤岗旅阻击
- 27日，中央军委纵队进驻土城
- 28日，红3、5军团、军委纵队、干部团在土城、青杠坡地区对尾追的川军郭勋祺旅、潘佐旅发起猛攻
- 29日凌晨，红军大部队分左中右三路，从元厚镇、土城镇向西渡过赤水河

### 二渡赤水

鉴于敌军主力已大部被红军吸引到川滇边境，黔北兵力空虚，红军决定出敌不意的回师东进，折回贵州。

- 2月18-20日三日内，在太平渡、二郎滩第二次渡过赤水河
- 24日占领桐梓
- 25日夜占领了娄山关
- 27日，在董公寺击溃了敌人3个团的阻击
- 28日晨再次攻占了遵义城

**遵义战役**历时五天，击溃和歼灭敌2个师又8个团，俘敌3000余，是中央红军战略转移以来取得的一次最大的胜利。

### 三渡赤水

蒋介石于1935年3月2日急忙飞往重庆，亲自指挥对红军的围攻，企图采取堡垒与重点进攻相结合的战法，南守北攻，围歼红军于遵义、鸭溪狭窄地区。

红军将计就计，伪装在遵义地区徘徊寻敌。3月16日从茅台第三次渡过赤水河，再入川南。

### 苟坝会议

3月10日1时，红一军团林彪、聂荣臻建议攻打打鼓新场。毛泽东坚决反对。会议从早上开到夜间，毛泽东被表决掉了前敌司令部政治委员职务。

深夜，毛泽东独自一人打着马灯，去到周恩来住处，说服周恩来后，又同周恩来一起去说服朱德。3月11日一早，周恩来提议继续召开会议，终于说服参会人员放弃进攻打鼓新场。

3月12日，成立了中共中央政治局最高军事指挥机构三人团（毛泽东、周恩来、王稼祥），进一步确立和巩固了毛泽东在党中央和红军中的领导地位。

### 四渡赤水

3月21日至22日，在二郎滩、太平渡之间四渡赤水河，把敌人的重兵甩在赤水河西岸，乘虚向南疾进，渡过乌江天险向贵阳方向挺进。

滇军奉命东调，红军主力穿过湘黔公路，以神速动作进入云南，在昆明附近虚晃一枪，直奔金沙江岸。

5月3日至9日，红1、红3、红5军团依靠六只小船，全部渡过了金沙江。`,
    relatedEvents: ['土城战役', '一渡赤水', '二渡赤水', '娄山关战役', '苟坝会议', '三渡赤水', '四渡赤水', '南渡乌江'],
    relatedPersons: ['毛泽东', '朱德', '周恩来', '林彪', '彭德怀', '罗炳辉']
  },

  // ========== 5. 学术研究 (E级) ==========
  {
    id: 'E-RES-001',
    title: '四渡赤水：110天的"得意之笔"',
    grade: 'E',
    category: '学术研究',
    categoryValue: 'research',
    date: '2026年',
    source: '陈晋 / 中央党史和文献研究院',
    description: '中央党史和文献研究院研究员陈晋的文章，"六渡"完整分析，毛泽东为何说四渡赤水是其军事生涯的"得意之笔"。',
    content: `1935年1月，红军离开遵义，移师北上，毛泽东开始指挥千军万马。但他的复出，却不是"一战封神"。毛泽东指挥打的第一仗土城战役，失利了。

行一棋不足以见智，听一曲不足以知音。土城失利引发的四渡赤水，使毛泽东获得"用兵如神"的美誉。他自己后来也说，四渡赤水是其军事生涯的"得意之笔"。

遵义会议期间，蒋介石部署40万兵力，四面合围，企图将只有3万多兵力的中央红军，围歼于川黔滇交界的狭小区域。从1月19日离开贵州北部遵义，到5月9日从云南北边渡过金沙江进入四川最南端，是中央红军摆脱敌军围追堵截惊心动魄的110天。

## 一渡赤水：被迫转向

遵义会议以后，红军打算从赤水河东岸一个叫土城的地方往北渡过长江到四川去，结果，在土城遭川军阻击，由于情报失误，敌人越打越多。毛泽东果断决策，放弃北渡长江计划，迅速撤出战斗，西渡赤水河。

## 二渡赤水：回马枪

红军进入云南的扎西地区，可还没站稳脚跟，北边的川军和南边的滇军对冲夹击而来。毛泽东提出：回看东边近处，有一个不经打的王家烈黔军，且毫无准备，何不掉头杀个回马枪，二渡赤水，再占遵义。

## 三渡赤水：虚晃一枪

蒋介石谨慎起来，再搬故伎，决定把堡垒主义和重点进攻结合起来，四面围困红军。毛泽东下令迅速撤离鲁班场战场，于3月16日晚上，率红军突然从东往西，三渡赤水，进入川南古蔺、叙永一带。

## 四渡赤水：跳出包围圈

三渡赤水后，毛泽东就让部队停下脚步，并让红军的电台全部静默，隐藏行踪，悄悄地等着敌军西进。3月21日晚上，率领红军在敌军的缝隙处立刻掉头向东，从二郎滩、太平渡两个渡口再次越过赤水河，进入黔北。

## 后续：乌江天险重飞渡 + 调虎离山袭金沙

严格说来，四渡赤水和紧接着的"乌江天险重飞渡""调虎离山袭金沙"，是一个完整过程，加起来是"六渡"。

### 红九军团佯动

让罗炳辉率红九军团，打着红旗大张旗鼓往北进发，摆出北上入川势不可挡的架势。

### 南渡乌江

红军主力突然掉头南下，于3月31日迅速渡过乌江，往贵阳方向奔来。

### 兵逼贵阳

毛泽东派一部红军在东边大张旗鼓地活动，似乎真的要东进湖南了。与此同时，红军又派当地的地下党员潜入贵阳城里撒传单，说红军马上要攻打贵阳了。

蒋介石情急之下，赶紧把在西边金沙江一线防堵红军的滇军部队，东调贵阳"勤王护驾"。这样一来，西边金沙江一带门户洞开。

### 入滇渡江

红军突然绕过贵阳向西而行，进入云南，在昆明附近虚晃一枪，直奔金沙江皎平渡于5月9日全部渡江而去。

## 核心评价

"这六渡传奇，妙在明确的目标感、方向感和果断灵活的游移变化相结合。目的就是钻出包围圈，只要能够跳出去，做什么或不做什么都是合理的。"

"毛泽东要的不是鱼死网破，而是鱼跃龙门。或声东击西，或指北打南，或调虎离山，或不动应变，哪怕三十五计都用完了，还有一计'走为上'。"

"打仗的事怎能照书本去打呢？你看的兵书，敌人比你更熟悉，关键在灵机一动。"

"你打你的，我打我的，打得赢就打，打不赢就走。"

"拿破仑说过：谁错误犯得最少，谁就是最杰出的将军。所有六渡，都是让对手作出错误判断。对手犯错，我就有机会——这是战场上的铁律！"

"事到万难须放胆。算到五六分，就可放胆放手。这就叫胆略。"

"没有胆略就没有机动和主动的选择和决策。没有胆略，就抢不到先机，再好的战机都会跑掉。"

"毛泽东和红军领导层真是不易呵！他们是在绝境中创造和运用'刀尖上的哲学'。"`,
    externalUrl: 'https://www.dswxyjy.org.cn/n1/2026/0512/c423724-40718269.html',
    relatedEvents: ['土城战役', '一渡赤水', '二渡赤水', '三渡赤水', '四渡赤水', '南渡乌江'],
    relatedPersons: ['毛泽东', '朱德', '周恩来', '林彪', '罗炳辉']
  },
  {
    id: 'E-RES-002',
    title: '第九章 四渡赤水（下）- 人民网',
    grade: 'E',
    category: '学术研究',
    categoryValue: 'research',
    date: '2016年',
    source: '人民网-党史频道 / 《长征记》',
    description: '《长征记》节选，详述三渡四渡经过，含大量历史细节。',
    content: `## 三渡、四渡赤水

### 茅台镇

贵州省茅台镇，位于赤水河东岸，当时约有几百户人家。镇上有三家较大的酒坊和许多家庭酿酒作坊，所出产的茅台酒闻名中外。红军进驻茅台镇后，没收了镇上土豪的财物、粮食与酒。

### 毛泽东的大计划

毛泽东早在鲁班场战斗发起之前，就已经开始构思着一个彻底跳出国民党军包围圈的大计划。其主要内容是：挥兵西进，实施大范围的佯动，把国民党军引向川南，然后再根据当时的情况，灵活机动，甩开追兵，争取主动。

### 三渡赤水

3月16日18时，中革军委下达《三渡赤水河的行动部署》命令，决定："我野战军决于今（16日）晚和17日12时以前，由茅台附近全部渡过赤水河西岸，寻求新的机动"。

16日晚至17日上午，红军各部从突击修复的茅台铁索浮桥和先期在珠沙堡、观音寺两个渡口架设的两座浮桥，从容渡过赤水河，进入川南，向古蔺、叙永方向前进。

### 疑兵之计

进入古蔺县境后，红军主力继续西进。19日，红军进到镇龙山，与驻守此地的川军魏楷部廖九甫团遭遇，红军立即发起攻击，川军仓皇溃退。

3月20日晚，蒋介石给部属颁布电令：
"以如许大军，包围该匪于狭小地区，此乃聚歼匪之良机。……剿匪成功，在此一举"

### 四渡赤水

3月20日，中革军委下达了四渡赤水的行动部署命令，令红1军团以一个团伪装主力，由铁厂、两河地区大张旗鼓地向古蔺前进，吸引川军、滇军向西，红军主力则立即折转东进，以"秘密、迅速"的动作，"坚决出敌不备"，限21日夜由二郎滩至林滩线渡过赤水河。

21日晚至22日，中央红军以神速、隐蔽的行动，从二郎滩、太平渡等渡口渡过赤水河，再入黔北，将国民党军的几十万追剿大军甩到了川南的古蔺周围与赤水河沿岸地区。

三渡赤水是公开的，意在调动国民党军入川南；而四渡赤水则是秘密的，意在跳出国民党军的包围圈。

## 再渡乌江

### 红九军团战略佯动

中革军委进一步明确红9军团任务，以马鬃岭地区为枢纽，"一向长干山，一向枫香坝，伪装主力活动"，牵制中央军周浑元、吴奇伟纵队。

红9军团与红军主力在马鬃岭分兵后，人造声势，召开群众大会，四处张贴标语，行军路上红旗招展，宿营地中炊烟四起。蒋介石对此深信不疑。

### 南渡乌江

3月28日，红军主力冒着狂风暴雨，从鸭溪、白腊坎之间国民党军部队封锁线的空隙穿越。3月29日，红军先遣部队红1师第3团消灭国民党军一个连，夺占乌江渡口。30、31日分别从大塘、江口、梯子岩等渡口南渡乌江。

## 威逼贵阳

4月2日，红军以一部兵力佯攻息烽，主力进至扎佐、狗场地区，直指贵阳。先头部队到达贵阳东南几十华里。

蒋介石深恐红军会乘虚攻城，令郭演达率部在城郊构筑工事，并秘密准备好轿子、马匹，准备一旦机场失守，就秘密出城逃命。

### 调出滇军

毛泽东精心设计了兵逼贵阳的妙棋，"攻其所必救"，借蒋介石之手，调出滇军。毛泽东在部署此次行动时，曾明确地指出："只要能将滇军调出来，就是胜利。"

蒋介石连续发出封封急电，令滇军将领孙渡率部"兼程猛进"，火速赶到贵阳保驾。

### 挥师入滇

4月7日，中革军委下达指示："我野战军决从贵阳、龙里之间南进"。4月8日，红军主力全部通过湘黔公路，以每天六十公里的速度，向云南方向疾速前进。

## 总结评价

四渡赤水，是红军长征史中最辉煌的一页。在几十万国民党军的围追堵截中，毛泽东指挥三万多红军大小四十余次作战，驰骋数千里，创造出了中外战争史上的奇迹。

国民党军高级将领们哀叹：
"共军转个弯，我们跑断腿"
"佯为东窜之图，实做西窥之计"
"贵阳之役，为共匪西窜最紧凑之一幕"

蒋介石也不得不承认自己的失败：
"我们有这许多军队来围剿，却任他东逃西窜，好像把我们军队玩弄一般，这实在是我们最可耻的事情！"

毛泽东的回答：
"三大战役固然打得很好，但你要了解中国军队的战略战术，还是要看四渡赤水。"`,
    externalUrl: 'http://dangshi.people.com.cn',
    relatedEvents: ['三渡赤水', '四渡赤水', '南渡乌江'],
    relatedPersons: ['毛泽东', '朱德', '林彪', '罗炳辉']
  },
  {
    id: 'E-RES-003',
    title: '论四渡赤水战役的世界意义',
    grade: 'E',
    category: '学术研究',
    categoryValue: 'research',
    date: '学术论文',
    source: '四川省情网 / 李后强等',
    description: '五维世界意义分析，从多个角度论述四渡赤水的历史价值。',
    externalUrl: 'https://www.sdcs1935.com',
    relatedEvents: ['一渡赤水', '二渡赤水', '三渡赤水', '四渡赤水'],
    relatedPersons: ['毛泽东', '朱德', '周恩来']
  },
  {
    id: 'E-RES-004',
    title: '苟坝会议：一盏马灯照亮中国革命',
    grade: 'E',
    category: '学术研究',
    categoryValue: 'research',
    date: '学术论文',
    source: '遵义的马克思主义学院',
    description: '详述苟坝会议的历史意义，毛泽东如何用一盏马灯说服周恩来。',
    externalUrl: 'https://www.sdcs1935.com',
    relatedEvents: ['苟坝会议', '三渡赤水', '四渡赤水'],
    relatedPersons: ['毛泽东', '周恩来', '朱德', '林彪']
  },

  // ========== 6. 纪念馆资料 (E/B级) ==========
  {
    id: 'B-MUS-001',
    title: '四渡赤水纪念馆简介',
    grade: 'B',
    category: '纪念馆',
    categoryValue: 'museum',
    date: '2007年建成',
    source: '四渡赤水纪念馆官网',
    description: '四渡赤水纪念馆官方介绍，含场馆信息、渡口数据等。',
    content: `## 基本信息

- 位置：贵州省遵义市习水县土城镇长征街
- 建成时间：2007年7月
- 等级：2020年升级为国家一级博物馆
- 组成：主馆、中国女红军纪念馆等十余个专题场馆

## 场馆群

已建成开放的场馆包括：

1. 四渡赤水纪念馆（主馆）
2. 女红军纪念馆
3. 红军医院纪念馆
4. 中国工农红军第九军团陈列馆
5. 土城毛泽东-周恩来住居陈列馆
6. 土城朱德住居陈列馆
7. 土城耿飚长征陈列馆
8. 苟坝会议陈列馆
9. 其他专题场馆

## 赤水河渡口

| 渡次 | 渡口位置 | 时间 |
|------|---------|------|
| 一渡 | 元厚镇、土城镇 | 1935年1月29日 |
| 二渡 | 太平渡、二郎滩 | 1935年2月18-21日 |
| 三渡 | 茅台镇 | 1935年3月16-17日 |
| 四渡 | 二郎滩、太平渡 | 1935年3月21-22日 |

## 其他相关纪念馆

### 四渡赤水太平渡陈列馆

- 位置：四川省泸州市古蔺县太平镇
- 建成时间：1958年（全国首个四渡赤水专题馆）
- 藏品：200多件文物

### 四渡赤水二郎滩陈列馆

- 位置：四川省泸州市古蔺县二郎镇`,
    externalUrl: 'https://www.sdcs1935.com',
    relatedEvents: ['土城战役', '一渡赤水', '二渡赤水', '三渡赤水', '四渡赤水'],
    relatedPersons: []
  },

  // ========== 7. 综合参考 (E级) ==========
  {
    id: 'E-REF-001',
    title: '四渡赤水战役概述 - 中国军网',
    grade: 'E',
    category: '综合参考',
    categoryValue: 'research',
    date: '2018年',
    source: '中国军网',
    description: '官方战役概述，遵义会议背景、战役经过、战略意义。',
    content: `## 遵义会议

1935年1月15日至17日，党中央在遵义召开了政治局扩大会议。会议结束了王明"左"倾冒险主义在党中央的统治，确立了以毛泽东为代表的新的中央的正确领导，成为中国革命从挫折走向胜利的一个伟大转折点。

## 战役经过

遵义会议后，红军进行了轻装和整编，在毛泽东等指挥下，采取高度机动灵活的运动战方针，迅速掌握了战略上的主动权。当时，蒋介石纠集其嫡系部队和川、黔、湘、滇、桂的军阀部队，共约150余个团的兵力，从四面八方向遵义地区合围。

### 一渡赤水

中央军委决定北渡长江，协同红4方面军在四川西北方面实行反攻，争取赤化四川。中央红军1月19日由遵义等地区出发，向川黔边之土城、赤水开进，打败黔军侯之担部和川军郭勋祺部，于29日一渡赤水河，向叙永、古蔺地区前进。

### 二渡赤水

为保存有生力量，同时鉴于敌主力大部被我吸引到川黔边境，黔北兵力空虚的情况，中央军委决定停止向川北发展。2月18日至21日，在太平渡、二郎滩二渡赤水河，攻占娄山关，数次击溃进攻娄山头之敌。28日再次占领遵义并在遵义西南的老鸦山、忠庄铺地区痛击援敌吴奇伟纵队，歼其2个师的大部。

**遵义战役**历时5天，击溃和歼灭敌人2个师又8个团，俘敌约3000人，是红军长征以来的第一个大胜仗。

### 三渡赤水

我军将计就计，故意在遵义地区徘徊，当敌军重新逼近时，又转兵西进，于3月16日经茅台三渡赤水河，再入川南，摆出北渡长江的姿态，把敌人主力引向赤水河以西地区。

### 四渡赤水

当敌人正在调动之际，我军又立即回师东进，重返贵州，于3月21日至22日，在二郎滩、太平渡之间四渡赤水河，把敌人的重兵甩在赤水河西岸，乘虚向南疾进，渡过乌江天险向贵阳方向挺进。

### 渡金沙江

滇军奉命东调，我军则采取声东击西的战术，主力穿过湘黔公路，以神速动作进入云南，在昆明附近虚晃一枪，即向西方向转进，直奔金沙江岸。

4月29日，中央军委发出《关于我军速渡金沙江在川西建立苏区根据地》的指示。5月3日至9日，红1、红3、红5军团依靠六只小船，全部渡过了金沙江。

## 战略意义

至此，中央红军摆脱了几十万敌军的围追堵截，实现了渡江北上的战略意图，取得了战略转移中具有决定意义的胜利。`,
    externalUrl: 'http://www.81.cn',
    relatedEvents: ['遵义会议', '一渡赤水', '二渡赤水', '三渡赤水', '四渡赤水'],
    relatedPersons: ['毛泽东', '朱德', '周恩来', '林彪', '彭德怀']
  },
  {
    id: 'E-REF-002',
    title: '知识图谱：权威史书获取指南',
    grade: 'E',
    category: '综合参考',
    categoryValue: 'research',
    date: '综合资料',
    source: '四渡赤水史料库',
    description: '关于四渡赤水权威史书的获取途径和阅读建议。',
    content: `## 权威史书获取指南

### 推荐书目

| 书名 | 出版社 | 年份 | 说明 |
|------|--------|------|------|
| 《国民党军追堵红军长征档案史料选编》中央部分 | 档案出版社 | 1987 | 中国第二历史档案馆编 |
| 《朱德军事文选》 | | | 含四渡赤水电报 |
| 《毛泽东军事文集》 | | | 含四渡赤水期间电报 |
| 《中共中央文件选集》 | | | 重要文件汇编 |
| 《长征记》 | 华夏出版社 | | 人民网授权节选 |
| 《长征——前所未有的故事》 | | | [美]索尔兹伯里著 |
| 《从转折走向辉煌——苟坝会议研究文集》 | 中央党校出版社 | 2007 | |
| 《大长征》 | 中共党史出版社 | 2006 | |
| 《四渡赤水在四川史话》 | | 2025 | 最新出版 |

### 档案获取途径

1. **蒋介石日记原件**
   - 保存地：美国斯坦福大学胡佛研究所
   - 时间跨度：1919-1972年，共63册
   - 可现场查阅、誊抄（需预约）

2. **俄罗斯共产国际档案**
   - 全称：俄罗斯国立社会政治史档案馆（RGASPI）
   - 地点：莫斯科
   - 相关全宗：全宗514（"中共"类）

3. **中央档案馆电报**
   - 地点：北京市丰台区
   - 不对外开放，需通过出版物间接获取

4. **第二历史档案馆原始档案**
   - 地点：南京市中山东路309号
   - 馆藏：国民党军队追堵红军长征相关档案近千件
   - 持单位介绍信现场查阅`,
    relatedEvents: [],
    relatedPersons: []
  }
])

onMounted(async () => {
  try {
    const catalog = await evidenceApi.listArchives({ limit: 500 })
    archives.value = catalog.map(normalizeArchive)
  } catch (error) {
    console.warn('档案目录 API 不可用，继续使用内置只读目录', error)
  }
})

const filteredArchives = computed(() => {
  return archives.value.filter(archive => {
    const matchSearch = !searchQuery.value || 
      archive.title.toLowerCase().includes(searchQuery.value.toLowerCase()) ||
      archive.description.toLowerCase().includes(searchQuery.value.toLowerCase())
    
    const matchCategory = selectedCategory.value === 'all' || 
      archive.categoryValue === selectedCategory.value
    
    const matchGrade = selectedGrade.value === 'all' || archive.grade === selectedGrade.value
    
    return matchSearch && matchCategory && matchGrade
  })
})

function toggleExpand(archive) {
  expandedId.value = expandedId.value === archive.id ? null : archive.id
}

function getCategoryName(value) {
  const cat = categories.find(c => c.value === value)
  return cat ? cat.label : value
}

function renderMarkdown(text) {
  if (!text) return ''
  // 仅允许本视图主动生成的少量标签，避免档案正文注入 HTML。
  return escapeHtml(text)
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n\n/g, '</p><p>')
    .replace(/\n/g, '<br>')
    .replace(/^/, '<p>')
    .replace(/$/, '</p>')
}
</script>

<style scoped>
.archive-view {
  padding: var(--space-lg);
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  background: linear-gradient(135deg, var(--paper-dark) 0%, var(--paper) 100%);
  border-radius: var(--radius-lg);
  padding: var(--space-xl);
  margin-bottom: var(--space-lg);
  border: 1px solid var(--border-light);
}

.page-title {
  font-family: var(--font-serif);
  font-size: var(--text-2xl);
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin: 0 0 var(--space-sm) 0;
  color: var(--ink);
}

.page-desc {
  font-size: var(--text-base);
  color: var(--ink-light);
  margin: 0;
}

/* 筛选栏 */
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-md);
  margin-bottom: var(--space-lg);
  padding: var(--space-md);
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
  align-items: center;
}

.search-box {
  flex: 1;
  min-width: 200px;
}

.search-input {
  width: 100%;
  padding: var(--space-sm) var(--space-md);
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  font-size: var(--text-base);
  background: var(--bg-card);
}

.search-input:focus {
  outline: none;
  border-color: var(--primary);
}

.category-filters {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-xs);
}

.category-btn {
  padding: var(--space-xs) var(--space-sm);
  background: var(--bg-secondary);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  font-size: var(--text-xs);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.category-btn:hover {
  background: var(--bg-tertiary);
}

.category-btn.active {
  background: var(--primary);
  color: var(--text-inverse);
  border-color: var(--primary);
}

.grade-filters {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
}

.filter-label {
  font-size: var(--text-xs);
  color: var(--text-secondary);
  margin-right: var(--space-xs);
}

.grade-filter-btn {
  padding: 2px 8px;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  cursor: pointer;
  transition: all var(--transition-fast);
  background: var(--bg-card);
}

.grade-filter-btn:hover {
  opacity: 0.8;
}

.grade-filter-btn.grade-A { color: var(--grade-a); border-color: var(--grade-a); }
.grade-filter-btn.grade-B { color: var(--grade-b); border-color: var(--grade-b); }
.grade-filter-btn.grade-C { color: var(--grade-c); border-color: var(--grade-c); }
.grade-filter-btn.grade-D { color: var(--grade-d); border-color: var(--grade-d); }
.grade-filter-btn.grade-E { color: var(--grade-e); border-color: var(--grade-e); }

.grade-filter-btn.active {
  background: currentColor;
  color: white;
}

/* 统计 */
.archive-stats {
  display: flex;
  gap: var(--space-lg);
  margin-bottom: var(--space-md);
  font-size: var(--text-sm);
  color: var(--text-secondary);
}

/* 档案列表 */
.archive-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.archive-card {
  background: linear-gradient(135deg, var(--paper) 0%, var(--paper-light) 100%);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  overflow: hidden;
  transition: all var(--transition-fast);
}

.archive-card:hover {
  box-shadow: var(--shadow-md);
}

.archive-card.expanded {
  border-color: var(--primary);
}

.card-main {
  padding: var(--space-lg);
  cursor: pointer;
}

.card-header {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin-bottom: var(--space-sm);
}

.archive-id {
  font-family: var(--font-serif);
  font-size: var(--text-xs);
  color: var(--text-secondary);
}

.grade-badge {
  padding: 2px 8px;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 600;
}

.grade-badge.grade-A { background: var(--grade-a-bg); color: var(--grade-a); }
.grade-badge.grade-B { background: var(--grade-b-bg); color: var(--grade-b); }
.grade-badge.grade-C { background: var(--grade-c-bg); color: var(--grade-c); }
.grade-badge.grade-D { background: var(--grade-d-bg); color: var(--grade-d); }
.grade-badge.grade-E { background: var(--grade-e-bg); color: var(--grade-e); }

.category-tag {
  font-size: var(--text-xs);
  color: var(--text-secondary);
  padding: 2px 6px;
  background: var(--bg-secondary);
  border-radius: var(--radius-sm);
}

.archive-title {
  font-family: var(--font-serif);
  font-size: var(--text-lg);
  color: var(--ink);
  margin: 0 0 var(--space-sm) 0;
}

.archive-desc {
  font-size: var(--text-sm);
  color: var(--ink-light);
  line-height: var(--leading-relaxed);
  margin: 0 0 var(--space-md) 0;
}

.card-meta {
  display: flex;
  gap: var(--space-lg);
  font-size: var(--text-xs);
  color: var(--text-secondary);
}

.meta-item {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
}

/* 展开内容 */
.card-expanded {
  padding: var(--space-lg);
  background: var(--paper-light);
  border-top: 1px solid var(--border-light);
}

.expanded-content {
  margin-bottom: var(--space-md);
}

.content-body {
  background: white;
  border-radius: var(--radius-md);
  padding: var(--space-lg);
}

.content-text {
  font-family: var(--font-document);
  font-size: var(--text-base);
  line-height: 2;
  color: var(--ink);
}

.content-text :deep(strong) {
  color: var(--primary);
}

.content-pdf,
.content-link {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-md);
  padding: var(--space-xl);
  background: white;
  border-radius: var(--radius-md);
  text-align: center;
}

.pdf-icon,
.link-icon {
  font-size: 48px;
}

.pdf-actions,
.link-actions {
  display: flex;
  gap: var(--space-md);
}

.action-btn {
  padding: var(--space-sm) var(--space-lg);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: 500;
  text-decoration: none;
  cursor: pointer;
  border: 1px solid var(--border-medium);
  background: var(--bg-secondary);
  color: var(--text-primary);
  transition: all var(--transition-fast);
}

.action-btn:hover {
  background: var(--bg-tertiary);
}

.action-btn.primary {
  background: var(--primary);
  color: var(--text-inverse);
  border-color: var(--primary);
}

.action-btn.primary:hover {
  background: var(--primary-dark);
}

.content-empty {
  padding: var(--space-xl);
  text-align: center;
  color: var(--text-secondary);
}

.expanded-meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-md);
  padding-top: var(--space-md);
  border-top: 1px dashed var(--border-light);
}

.related-events,
.related-persons {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  flex-wrap: wrap;
}

.meta-label {
  font-size: var(--text-xs);
  color: var(--text-secondary);
}

.related-tag {
  padding: 2px 8px;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
}

.related-tag.event {
  background: var(--bg-secondary);
  color: var(--text-secondary);
}

.related-tag.person {
  background: var(--primary);
  color: var(--text-inverse);
}

.collapse-btn {
  margin-top: var(--space-md);
  padding: var(--space-xs) var(--space-md);
  background: transparent;
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  color: var(--text-secondary);
  cursor: pointer;
  width: 100%;
  transition: all var(--transition-fast);
}

.collapse-btn:hover {
  background: var(--bg-secondary);
}

/* 空状态 */
.empty-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: var(--space-2xl);
  color: var(--text-secondary);
}

.empty-icon {
  font-size: 48px;
  margin-bottom: var(--space-md);
  opacity: 0.5;
}

/* 响应式 */
@media (max-width: 768px) {
  .filter-bar {
    flex-direction: column;
    align-items: stretch;
  }

  .category-filters {
    justify-content: center;
  }

  .card-meta {
    flex-direction: column;
    gap: var(--space-xs);
  }
}
</style>
