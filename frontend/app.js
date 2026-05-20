// ── 样本数据 ──────────────────────────────────────────────────────────────
const MODULES = {
  intrusion: {
    label: '人员侵入检测',
    desc: '基于 <strong>YOLOv8n</strong> 人体检测模型，结合多边形禁区配置，实时判断人员是否进入危险区域。触发侵入后持续告警并截图存档。',
    samples: [
      {
        id: 'intrusion_0_te10',
        name: '场景 0-TE10',
        type: 'video',
        src: '../output/videos_h264/0_te10_processed.mp4',
        thumb: '../output/screenshots/thumbs/0_te10.jpg',
        tags: ['video', 'alarm'],
        stats: [
          { label: '检测模型',   value: 'YOLOv8n' },
          { label: '禁区标注',   value: '广角专用', cls: 'value-blue' },
          { label: '总帧数',     value: '173' },
          { label: '告警次数',   value: '1 次', cls: 'value-red' },
          { label: '触发帧',     value: '#58（1 人侵入）', cls: 'value-red' },
        ],
        alerts: [
          { level: 'alarm', text: '第 58 帧检测到人员进入禁区，触发告警' },
          { level: 'warn',  text: '建议立即清场并检查围栏' },
        ],
      },
      {
        id: 'intrusion_0_te15',
        name: '场景 0-TE15',
        type: 'video',
        src: '../output/videos_h264/0_te15_processed.mp4',
        thumb: '../output/screenshots/thumbs/0_te15.jpg',
        tags: ['video', 'alarm'],
        stats: [
          { label: '检测模型',   value: 'YOLOv8n' },
          { label: '禁区标注',   value: '广角专用', cls: 'value-blue' },
          { label: '总帧数',     value: '223' },
          { label: '告警次数',   value: '1 次', cls: 'value-red' },
          { label: '触发帧',     value: '#5，#22 解除', cls: 'value-yellow' },
        ],
        alerts: [
          { level: 'alarm', text: '第 5 帧检测到人员侵入，第 22 帧告警解除' },
        ],
      },
      {
        id: 'intrusion_4_te1',
        name: '场景 4-TE1',
        type: 'video',
        src: '../output/videos_h264/4_te1_processed.mp4',
        thumb: '../output/screenshots/thumbs/4_te1.jpg',
        tags: ['video', 'safe'],
        stats: [
          { label: '检测模型',   value: 'YOLOv8n' },
          { label: '告警次数',   value: '0 次', cls: 'value-green' },
          { label: '状态',       value: '全程合规', cls: 'value-green' },
        ],
        alerts: [
          { level: 'safe', text: '全程未检测到人员侵入禁区' },
        ],
      },
      {
        id: 'intrusion_4_te13',
        name: '场景 4-TE13',
        type: 'video',
        src: '../output/videos_h264/4_te13_processed.mp4',
        thumb: '../output/screenshots/thumbs/4_te13.jpg',
        tags: ['video', 'safe'],
        stats: [
          { label: '检测模型',   value: 'YOLOv8n' },
          { label: '禁区标注',   value: '广角专用', cls: 'value-blue' },
          { label: '总帧数',     value: '213' },
          { label: '告警次数',   value: '0 次', cls: 'value-green' },
          { label: '状态',       value: '全程合规', cls: 'value-green' },
        ],
        alerts: [
          { level: 'safe', text: '全程未检测到人员侵入禁区' },
        ],
      },
      {
        id: 'intrusion_4_te23',
        name: '场景 4-TE23',
        type: 'video',
        src: '../output/videos_h264/4_te23_processed.mp4',
        thumb: '../output/screenshots/thumbs/4_te23.jpg',
        tags: ['video', 'safe'],
        stats: [
          { label: '检测模型',   value: 'YOLOv8n' },
          { label: '告警次数',   value: '0 次', cls: 'value-green' },
          { label: '状态',       value: '全程合规', cls: 'value-green' },
        ],
        alerts: [
          { level: 'safe', text: '全程未检测到人员侵入禁区' },
        ],
      },
    ],
  },

  fire: {
    label: '火焰烟雾检测',
    desc: '使用基于 <strong>YOLOv8 分割模型</strong>的火焰/烟雾检测器，支持像素级掩码标注。连续多帧检测到火焰后触发告警，适用于低画质监控场景。',
    samples: [
      {
        id: 'fire_forest',
        name: '森林火灾',
        type: 'video',
        src: '../output/videos_h264/fire_ForestFire1_processed.mp4',
        thumb: '../output/screenshots/thumbs/fire_ForestFire1.jpg',
        tags: ['video', 'alarm'],
        stats: [
          { label: '检测模型',   value: 'YOLOv8-seg' },
          { label: '目标类别',   value: 'Fire / Smoke' },
          { label: '告警状态',   value: '触发', cls: 'value-red' },
          { label: '置信度阈值', value: '0.35' },
        ],
        alerts: [
          { level: 'alarm', text: '检测到大范围火焰，立即启动疏散' },
          { level: 'alarm', text: '烟雾浓度持续升高' },
        ],
        snap: '../output/screenshots/snap_fire_ForestFire1.jpg',
      },
      {
        id: 'fire_controlled',
        name: '受控燃烧',
        type: 'video',
        src: '../output/videos_h264/fire_controlled3_processed.mp4',
        thumb: '../output/screenshots/thumbs/fire_controlled3.jpg',
        tags: ['video', 'warn'],
        stats: [
          { label: '检测模型',   value: 'YOLOv8-seg' },
          { label: '目标类别',   value: 'Fire / Smoke' },
          { label: '告警状态',   value: '警告', cls: 'value-yellow' },
          { label: '置信度阈值', value: '0.35' },
        ],
        alerts: [
          { level: 'warn',  text: '检测到小范围受控燃烧，请保持观察' },
        ],
        snap: '../output/screenshots/snap_fire_controlled3.jpg',
      },
      {
        id: 'fire_backyard',
        name: '后院火灾',
        type: 'video',
        src: '../output/videos_h264/fire_fBackYardFire_processed.mp4',
        thumb: '../output/screenshots/thumbs/fire_fBackYardFire.jpg',
        tags: ['video', 'alarm'],
        stats: [
          { label: '检测模型',   value: 'YOLOv8-seg' },
          { label: '目标类别',   value: 'Fire / Smoke' },
          { label: '告警状态',   value: '触发', cls: 'value-red' },
          { label: '置信度阈值', value: '0.35' },
        ],
        alerts: [
          { level: 'alarm', text: '检测到明火，需立即处置' },
        ],
        snap: '../output/screenshots/snap_fire_fBackYardFire.jpg',
      },
      {
        id: 'fire_fire1',
        name: '明火场景',
        type: 'video',
        src: '../output/videos_h264/fire_fire1_processed.mp4',
        thumb: '../output/screenshots/thumbs/fire_fire1.jpg',
        tags: ['video', 'alarm'],
        stats: [
          { label: '检测模型',   value: 'YOLOv8-seg' },
          { label: '目标类别',   value: 'Fire / Smoke' },
          { label: '告警状态',   value: '触发', cls: 'value-red' },
          { label: '置信度阈值', value: '0.35' },
        ],
        alerts: [
          { level: 'alarm', text: '持续检测到火焰，请立即疏散周边人员' },
        ],
        snap: '../output/screenshots/snap_fire_fire1.jpg',
      },
    ],
  },

  helmet: {
    label: '安全帽检测',
    desc: '使用 <strong>YOLO11m（luisarizmendi/hardhat-or-hat v2）</strong> 三分类模型，区分安全帽（helmet）、普通帽子（hat）和裸头（no_helmet）。相比仅二分类的旧模型，能有效识别普通帽子伪装为安全帽的场景。',
    samples: [
      {
        id: 'helmet_v2_video',
        name: '工地视频（新模型 v2）',
        type: 'video',
        src: '../output/videos_h264/hardhat_v2_result.mp4',
        thumb: '../output/screenshots/thumbs/helmet_v2.jpg',
        tags: ['video', 'warn'],
        stats: [
          { label: '检测模型',   value: 'YOLO11m v2' },
          { label: '类别',       value: 'helmet / hat / no_helmet' },
          { label: '总帧数',     value: '900' },
          { label: '违规帧数',   value: '180 (20%)', cls: 'value-yellow' },
          { label: '裸头检测',   value: '244 次', cls: 'value-red' },
        ],
        alerts: [
          { level: 'warn',  text: '20% 的帧出现未佩戴安全帽情况' },
          { level: 'safe',  text: '安全帽检测正常，大部分人员合规' },
        ],
      },
      {
        id: 'helmet_old_video',
        name: '工地视频（旧模型对比）',
        type: 'video',
        src: '../output/videos_h264/helmet_13921039-sd_426_240_30fps.mp4',
        thumb: '../output/screenshots/thumbs/helmet_old.jpg',
        tags: ['video', 'safe'],
        stats: [
          { label: '检测模型',   value: 'YOLOv8m（旧）' },
          { label: '类别',       value: 'Hardhat / NO-Hardhat' },
          { label: '总帧数',     value: '900' },
          { label: '违规帧数',   value: '0 (0%)', cls: 'value-green' },
          { label: '说明',       value: '普通帽误判为安全帽', cls: 'value-yellow' },
        ],
        alerts: [
          { level: 'warn', text: '旧模型将普通帽子误判为安全帽，存在漏报风险' },
        ],
      },
      {
        id: 'helmet_images',
        name: '图片检测样本（8 张）',
        type: 'images',
        thumb: '../output/screenshots/helmet_wearing_1.jpg',
        tags: ['image'],
        images: [
          { src: '../output/screenshots/helmet_wearing_1.jpg',   caption: 'wearing_1 - 合规' },
          { src: '../output/screenshots/helmet_wearing_2.jpg',   caption: 'wearing_2 - 违规（办公室）' },
          { src: '../output/screenshots/helmet_no_helmet_1.jpg', caption: 'no_helmet_1 - 合规' },
          { src: '../output/screenshots/helmet_no_helmet_2.jpg', caption: 'no_helmet_2 - 违规' },
          { src: '../output/screenshots/helmet_no_helmet_3.jpg', caption: 'no_helmet_3 - 违规' },
          { src: '../output/screenshots/helmet_no_helmet_4.jpg', caption: 'no_helmet_4 - 违规' },
          { src: '../output/screenshots/helmet_wearing_3.jpg',   caption: 'wearing_3 - 无检测' },
          { src: '../output/screenshots/helmet_wearing_4.jpg',   caption: 'wearing_4 - 无检测' },
        ],
        stats: [
          { label: '检测模型',   value: 'YOLOv8m（旧）' },
          { label: '图片总数',   value: '8 张' },
          { label: '合规',       value: '6 人', cls: 'value-green' },
          { label: '违规',       value: '8 人', cls: 'value-red' },
          { label: '违规率',     value: '57.1%', cls: 'value-red' },
        ],
        alerts: [
          { level: 'alarm', text: '超过半数检测到违规（未佩戴安全帽）' },
          { level: 'warn',  text: '图片来自 Unsplash，部分为非工地场景' },
        ],
      },
    ],
  },
};

// ── 状态 ──────────────────────────────────────────────────────────────────
let currentModule = 'intrusion';

// ── DOM ───────────────────────────────────────────────────────────────────
const gridView   = document.getElementById('grid-view');
const detailView = document.getElementById('detail-view');
const sampleGrid = document.getElementById('sample-grid');
const moduleDesc = document.getElementById('module-desc');
const detailTitle = document.getElementById('detail-title');
const detailMedia = document.getElementById('detail-media');
const detailInfo  = document.getElementById('detail-info');
const backBtn     = document.getElementById('back-btn');
const lightbox    = document.getElementById('lightbox');
const lightboxImg = document.getElementById('lightbox-img');
const lightboxClose = document.getElementById('lightbox-close');

// ── Tag 渲染 ──────────────────────────────────────────────────────────────
const TAG_MAP = {
  video: ['tag-video', '视频'],
  image: ['tag-image', '图片'],
  alarm: ['tag-alarm', '告警'],
  safe:  ['tag-safe',  '合规'],
  warn:  ['tag-warn',  '警告'],
};

function renderTags(tags) {
  return tags.map(t => {
    const [cls, label] = TAG_MAP[t] || ['', t];
    return `<span class="tag ${cls}">${label}</span>`;
  }).join('');
}

// ── 网格渲染 ──────────────────────────────────────────────────────────────
function renderGrid(moduleKey) {
  const mod = MODULES[moduleKey];
  moduleDesc.innerHTML = mod.desc;
  sampleGrid.innerHTML = mod.samples.map(s => `
    <div class="sample-card" data-id="${s.id}">
      ${s.thumb
        ? `<img class="card-thumb" src="${s.thumb}" alt="${s.name}" loading="lazy">`
        : `<div class="card-thumb-placeholder">📹</div>`
      }
      <div class="card-body">
        <div class="card-name">${s.name}</div>
        <div class="card-meta">${renderTags(s.tags)}</div>
      </div>
    </div>
  `).join('');

  sampleGrid.querySelectorAll('.sample-card').forEach(card => {
    card.addEventListener('click', () => showDetail(moduleKey, card.dataset.id));
  });
}

// ── 详情渲染 ──────────────────────────────────────────────────────────────
function showDetail(moduleKey, sampleId) {
  const sample = MODULES[moduleKey].samples.find(s => s.id === sampleId);
  if (!sample) return;

  detailTitle.textContent = sample.name;

  // 媒体区域
  if (sample.type === 'video') {
    detailMedia.innerHTML = `
      <video controls autoplay muted loop style="width:100%">
        <source src="${sample.src}" type="video/mp4">
      </video>
      ${sample.snap ? `
        <div style="padding:12px;border-top:1px solid var(--border)">
          <div style="font-size:12px;color:var(--text-muted);margin-bottom:8px">检测截图</div>
          <img src="${sample.snap}" style="width:100%;border-radius:6px;cursor:zoom-in"
               onclick="openLightbox('${sample.snap}')">
        </div>` : ''}
    `;
  } else if (sample.type === 'images') {
    const imgs = sample.images.map(img =>
      `<img src="${img.src}" alt="${img.caption}" title="${img.caption}"
            onclick="openLightbox('${img.src}')" loading="lazy">`
    ).join('');
    detailMedia.innerHTML = `<div class="img-grid">${imgs}</div>`;
  }

  // 信息面板
  const statsHtml = sample.stats.map(r =>
    `<div class="info-row">
       <span class="label">${r.label}</span>
       <span class="value ${r.cls || ''}">${r.value}</span>
     </div>`
  ).join('');

  const alertsHtml = (sample.alerts || []).map(a =>
    `<div class="alarm-item ${a.level}">${a.text}</div>`
  ).join('');

  detailInfo.innerHTML = `
    <div class="info-card">
      <h3>检测统计</h3>
      ${statsHtml}
    </div>
    ${alertsHtml ? `
    <div class="info-card">
      <h3>告警信息</h3>
      <div class="alarm-list">${alertsHtml}</div>
    </div>` : ''}
  `;

  gridView.classList.add('hidden');
  detailView.classList.remove('hidden');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ── 返回网格 ──────────────────────────────────────────────────────────────
backBtn.addEventListener('click', () => {
  // 停止视频播放
  detailMedia.querySelectorAll('video').forEach(v => v.pause());
  detailView.classList.add('hidden');
  gridView.classList.remove('hidden');
});

// ── Tab 切换 ──────────────────────────────────────────────────────────────
document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentModule = btn.dataset.module;

    // 若在详情页则先返回
    if (!detailView.classList.contains('hidden')) {
      detailMedia.querySelectorAll('video').forEach(v => v.pause());
      detailView.classList.add('hidden');
      gridView.classList.remove('hidden');
    }

    renderGrid(currentModule);
  });
});

// ── 灯箱 ─────────────────────────────────────────────────────────────────
function openLightbox(src) {
  lightboxImg.src = src;
  lightbox.classList.remove('hidden');
}
lightboxClose.addEventListener('click', () => lightbox.classList.add('hidden'));
lightbox.addEventListener('click', e => {
  if (e.target === lightbox) lightbox.classList.add('hidden');
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') lightbox.classList.add('hidden');
});

// ── 初始化 ────────────────────────────────────────────────────────────────
renderGrid(currentModule);
