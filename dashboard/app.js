// AEO & SEO Platform Dashboard Scripts
// Handles navigation, API calls, and chart generation

document.addEventListener('DOMContentLoaded', () => {
  // Navigation Tabs
  const navItems = document.querySelectorAll('.nav-item');
  const tabContents = document.querySelectorAll('.tab-content');
  const currentTabTitle = document.getElementById('current-tab-title');
  const currentTabDesc = document.getElementById('current-tab-desc');

  const tabMeta = {
    'audit-tab': {
      title: 'Audit Dashboard',
      desc: 'Run content audits and track answer engine optimization readiness.'
    },
    'brief-tab': {
      title: 'Brief Generator',
      desc: 'Produce structured guidelines that help content writers capture featured snippets & AI mentions.'
    },
    'tools-tab': {
      title: 'Schema & Meta Tools',
      desc: 'Generate search engine and answer engine friendly structured markup.'
    }
  };

  navItems.forEach(item => {
    item.addEventListener('click', () => {
      const targetTab = item.getAttribute('data-tab');
      
      // Update sidebar nav items
      navItems.forEach(nav => nav.classList.remove('active'));
      item.classList.add('active');

      // Update tab contents
      tabContents.forEach(content => content.classList.remove('active'));
      document.getElementById(targetTab).classList.add('active');

      // Update headers
      if (tabMeta[targetTab]) {
        currentTabTitle.textContent = tabMeta[targetTab].title;
        currentTabDesc.textContent = tabMeta[targetTab].desc;
      }
    });
  });

  // Chart References
  let clicksChart = null;
  let intentChart = null;

  // Initialize empty placeholder charts
  initPlaceholderCharts();

  // ── AUDIT OPERATIONS ────────────────────────────────────────────────────────

  const runAuditBtn = document.getElementById('run-audit-btn');
  const auditUrlInput = document.getElementById('audit-url');
  const auditKeywordsInput = document.getElementById('audit-keywords');
  const auditLoader = document.getElementById('audit-loader');
  const auditResultsArea = document.getElementById('audit-results-area');

  runAuditBtn.addEventListener('click', async () => {
    const url = auditUrlInput.value.trim();
    const keywordsRaw = auditKeywordsInput.value.trim();
    
    if (!url || !keywordsRaw) {
      alert('Please fill out both the URL and keyword inputs.');
      return;
    }

    const keywords = keywordsRaw.split(',').map(k => k.trim()).filter(k => k.length > 0);

    // Show Loader
    auditLoader.classList.remove('hidden');
    auditResultsArea.style.opacity = '0.3';
    runAuditBtn.disabled = true;

    try {
      const response = await fetch('/api/audit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          url: url,
          keywords: keywords,
          brand_name: "",
          include_cwv: true,
          include_keywords: true,
          include_ai_benchmark: true
        })
      });

      const resData = await response.json();
      if (resData.success) {
        updateAuditUI(resData.data);
      } else {
        alert('Audit failed: ' + (resData.detail || 'Unknown error'));
      }
    } catch (err) {
      console.error(err);
      alert('Network or server error while executing audit.');
    } finally {
      auditLoader.classList.add('hidden');
      auditResultsArea.style.opacity = '1';
      runAuditBtn.disabled = false;
    }
  });

  function updateAuditUI(data) {
    // 1. Update Gauges
    updateGauge('aeo', data.aeo_score.total, data.aeo_score.grade, data.aeo_score.band);
    updateGauge('geo', data.geo_score.total, data.geo_score.grade, data.geo_score.band);
    updateGauge('onpage', data.onpage_score.total, data.onpage_score.grade, data.onpage_score.band);
    
    const cwvScore = data.cwv ? data.cwv.performance_score : 80;
    const cwvBand = cwvScore >= 80 ? 'Good' : cwvScore >= 50 ? 'Needs Improvement' : 'Poor';
    const cwvGrade = cwvScore >= 80 ? 'A' : cwvScore >= 50 ? 'C' : 'F';
    updateGauge('cwv', cwvScore, cwvGrade, cwvBand);

    // 2. Update Recommendations
    const recList = document.getElementById('rec-list');
    recList.innerHTML = '';
    
    const allRecs = [
      ...(data.aeo_score.recommendations || []),
      ...(data.geo_score.recommendations || []),
      ...(data.cwv ? data.cwv.recommendations : [])
    ];

    if (allRecs.length === 0) {
      recList.innerHTML = '<li class="text-center">No major optimizations needed! Good job.</li>';
    } else {
      allRecs.slice(0, 8).forEach(rec => {
        const li = document.createElement('li');
        li.textContent = rec;
        recList.appendChild(li);
      });
    }

    // 3. Update Keyword Table
    const tableBody = document.querySelector('#keywords-table tbody');
    tableBody.innerHTML = '';

    if (data.keyword_report && data.keyword_report.keywords && data.keyword_report.keywords.length > 0) {
      data.keyword_report.keywords.forEach(kw => {
        // Map intent from intent analysis if present
        let matchedIntent = 'informational';
        if (data.intent_analysis && data.intent_analysis.results) {
          const matched = data.intent_analysis.results.find(r => r.keyword.toLowerCase() === kw.keyword.toLowerCase());
          if (matched) matchedIntent = matched.intent;
        }

        const badgeClass = getBadgeClass(matchedIntent);

        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td><strong>${kw.keyword}</strong></td>
          <td><span class="badge ${badgeClass}">${matchedIntent}</span></td>
          <td>#${kw.position.toFixed(1)}</td>
          <td>${kw.clicks.toLocaleString()}</td>
          <td>${kw.impressions.toLocaleString()}</td>
          <td>${kw.ctr.toFixed(1)}%</td>
        `;
        tableBody.appendChild(tr);
      });
    } else {
      tableBody.innerHTML = '<tr class="placeholder-row"><td colspan="6" class="text-center">No keyword rankings returned.</td></tr>';
    }

    // 4. Update Charts
    updateCharts(data);
  }

  function updateGauge(type, val, grade, band) {
    const numEl = document.getElementById(`${type}-score-num`);
    const gradeEl = document.getElementById(`${type}-score-grade`);
    const bandEl = document.getElementById(`${type}-score-band`);
    const valCircle = document.querySelector(`.${type}-gauge-val`);

    if (numEl) numEl.textContent = val;
    if (gradeEl) gradeEl.textContent = grade;
    if (bandEl) {
      bandEl.textContent = band;
      bandEl.className = 'badge'; // Reset classes
      if (val >= 80) bandEl.classList.add('badge-good');
      else if (val >= 50) bandEl.classList.add('badge-warn');
      else bandEl.classList.add('badge-bad');
    }

    // Set dial progress (282 corresponds to empty, 0 to 100% full)
    if (valCircle) {
      const offset = 282 - (282 * (val / 100));
      valCircle.style.strokeDashoffset = offset;
    }
  }

  function getBadgeClass(intent) {
    switch (intent.toLowerCase()) {
      case 'informational': return 'badge-info';
      case 'transactional': return 'badge-good';
      case 'conversational': return 'badge-purple';
      case 'navigational': return 'badge-neutral';
      default: return 'badge-neutral';
    }
  }

  // ── CHART CREATION & UPDATES ────────────────────────────────────────────────

  function initPlaceholderCharts() {
    // Clicks Trend Chart Placeholder
    const clicksCtx = document.getElementById('clicksTrendChart').getContext('2d');
    clicksChart = new Chart(clicksCtx, {
      type: 'line',
      data: {
        labels: ['Day 1', 'Day 5', 'Day 10', 'Day 15', 'Day 20', 'Day 25', 'Day 28'],
        datasets: [{
          label: 'Organic Clicks',
          data: [0, 0, 0, 0, 0, 0, 0],
          borderColor: '#6366f1',
          backgroundColor: 'rgba(99, 102, 241, 0.1)',
          fill: true,
          tension: 0.4
        }]
      },
      options: getChartOptions()
    });

    // Intent Chart Placeholder
    const intentCtx = document.getElementById('intentChart').getContext('2d');
    intentChart = new Chart(intentCtx, {
      type: 'doughnut',
      data: {
        labels: ['Informational', 'Conversational', 'Transactional', 'Navigational'],
        datasets: [{
          data: [25, 25, 25, 25],
          backgroundColor: ['#06b6d4', '#a855f7', '#10b981', '#94a3b8'],
          borderWidth: 0
        }]
      },
      options: getDoughnutOptions()
    });
  }

  function updateCharts(data) {
    // 1. Clicks Trend Update
    if (data.keyword_report && data.keyword_report.keywords) {
      const kwList = data.keyword_report.keywords;
      const clicks = kwList.map(k => k.clicks).sort((a,b) => a - b);
      const labels = kwList.map((k, i) => `Kw ${i+1}`);
      
      clicksChart.data.labels = labels;
      clicksChart.data.datasets[0].data = clicks;
      clicksChart.data.datasets[0].label = 'Organic Clicks by Keyword';
      clicksChart.update();
    }

    // 2. Intent Distribution Update
    if (data.intent_analysis && data.intent_analysis.distribution) {
      const dist = data.intent_analysis.distribution;
      intentChart.data.datasets[0].data = [
        dist.informational || 0,
        dist.conversational || 0,
        dist.transactional || 0,
        dist.navigational || 0
      ];
      intentChart.update();
    }
  }

  function getChartOptions() {
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false }
      },
      scales: {
        x: {
          grid: { color: 'rgba(255, 255, 255, 0.05)' },
          ticks: { color: '#94a3b8', font: { family: 'Plus Jakarta Sans' } }
        },
        y: {
          grid: { color: 'rgba(255, 255, 255, 0.05)' },
          ticks: { color: '#94a3b8', font: { family: 'Plus Jakarta Sans' } }
        }
      }
    };
  }

  function getDoughnutOptions() {
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            color: '#94a3b8',
            font: { family: 'Plus Jakarta Sans', size: 11 },
            boxWidth: 12,
            padding: 15
          }
        }
      },
      cutout: '70%'
    };
  }

  // ── BRIEF GENERATOR ─────────────────────────────────────────────────────────

  const generateBriefBtn = document.getElementById('generate-brief-btn');
  const briefKwInput = document.getElementById('brief-kw');
  const briefTargetUrlInput = document.getElementById('brief-target-url');
  const briefCompetitorsInput = document.getElementById('brief-competitors');
  const briefLoader = document.getElementById('brief-loader');
  const briefPlaceholder = document.getElementById('brief-placeholder');
  const briefContent = document.getElementById('brief-content');
  const downloadBriefBtn = document.getElementById('download-brief-btn');

  let activeBriefMarkdown = '';

  generateBriefBtn.addEventListener('click', async () => {
    const keyword = briefKwInput.value.trim();
    const targetUrl = briefTargetUrlInput.value.trim();
    const competitorsRaw = briefCompetitorsInput.value.trim();

    if (!keyword) {
      alert('Focus keyword is required to generate a brief.');
      return;
    }

    const competitors = competitorsRaw.split(',').map(c => c.trim()).filter(c => c.length > 0);

    // Show loaders
    briefPlaceholder.classList.add('hidden');
    briefContent.classList.add('hidden');
    downloadBriefBtn.classList.add('hidden');
    briefLoader.classList.remove('hidden');
    generateBriefBtn.disabled = true;

    try {
      const response = await fetch('/api/brief', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          keyword: keyword,
          target_url: targetUrl,
          competitors: competitors,
          paa_questions: []
        })
      });

      const resData = await response.json();
      if (resData.success) {
        renderBrief(resData.brief);
      } else {
        alert('Brief generation failed.');
        briefPlaceholder.classList.remove('hidden');
      }
    } catch (err) {
      console.error(err);
      alert('Error connecting to brief API.');
      briefPlaceholder.classList.remove('hidden');
    } finally {
      briefLoader.classList.add('hidden');
      generateBriefBtn.disabled = false;
    }
  });

  function renderBrief(brief) {
    briefContent.classList.remove('hidden');
    downloadBriefBtn.classList.remove('hidden');
    
    // Create preview HTML
    let html = `
      <h1>Content Brief: ${brief.keyword.toUpperCase()}</h1>
      <p><strong>Intent Category:</strong> ${brief.intent.toUpperCase()}</p>
      <p><strong>Target Word Count:</strong> ~${brief.target_word_count} words</p>
      <p><strong>Tone Guidelines:</strong> ${brief.tone}</p>
      
      <h2>On-Page Meta Guidelines</h2>
      <ul>
        <li><strong>Suggested Title Tag:</strong> ${brief.title_tag}</li>
        <li><strong>Suggested Meta Description:</strong> ${brief.meta_description}</li>
        <li><strong>Recommended Heading H1:</strong> ${brief.h1}</li>
        <li><strong>Structured Schema:</strong> ${brief.schema_types.join(', ')}</li>
      </ul>

      <h2>Recommended Outline & H2/H3 Structure</h2>
    `;

    brief.sections.forEach(sec => {
      html += `
        <h3>H${sec.level} ${sec.heading}</h3>
        <p><em>Target words: ${sec.words} | Notes: ${sec.notes}</em></p>
      `;
    });

    html += `<h2>Featured Snippet & AEO Opportunities</h2><ul>`;
    brief.aeo_tips.forEach(tip => {
      html += `<li>${tip}</li>`;
    });
    html += `</ul>`;

    html += `<h2>GEO / AI Summary Opportunities</h2><ul>`;
    brief.geo_tips.forEach(tip => {
      html += `<li>${tip}</li>`;
    });
    html += `</ul>`;

    briefContent.innerHTML = html;

    // Build raw Markdown content for download
    activeBriefMarkdown = `# Content Brief: ${brief.keyword}
**Target Word Count:** ${brief.target_word_count}
**Search Intent:** ${brief.intent}
**Tone:** ${brief.tone}
**Required Schema:** ${brief.schema_types.join(', ')}

## Metadata Suggestion
- **Title:** ${brief.title_tag}
- **Meta Description:** ${brief.meta_description}
- **H1 Header:** ${brief.h1}

## Headings Outline
`;

    brief.sections.forEach(sec => {
      activeBriefMarkdown += `\n${'#'.repeat(sec.level + 1)} ${sec.heading}\n- Word target: ~${sec.words} words\n- Notes: ${sec.notes}\n`;
    });

    activeBriefMarkdown += `\n## AEO Capture Checklists\n`;
    brief.aeo_tips.forEach(tip => activeBriefMarkdown += `- [ ] ${tip}\n`);

    activeBriefMarkdown += `\n## GEO AI Optimization Checklists\n`;
    brief.geo_tips.forEach(tip => activeBriefMarkdown += `- [ ] ${tip}\n`);
  }

  // Download Brief
  downloadBriefBtn.addEventListener('click', () => {
    if (!activeBriefMarkdown) return;
    const blob = new Blob([activeBriefMarkdown], { type: 'text/markdown' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `content_brief_${briefKwInput.value.trim().replace(/\s+/g, '_')}.md`;
    a.click();
  });

  // ── SCHEMA & META GENERATOR TOOLS ───────────────────────────────────────────

  const toolSelectSchema = document.getElementById('tool-select-schema');
  const toolSelectMeta = document.getElementById('tool-select-meta');
  const schemaToolPanel = document.getElementById('schema-tool-panel');
  const metaToolPanel = document.getElementById('meta-tool-panel');
  const metaScoreArea = document.getElementById('meta-score-area');
  const metaScoreVal = document.getElementById('meta-score-val');
  const metaRecList = document.getElementById('meta-rec-list');
  const markupCodeBlock = document.getElementById('markup-code-block');
  const copyMarkupBtn = document.getElementById('copy-markup-btn');

  // Toggle sub-tools
  toolSelectSchema.addEventListener('click', () => {
    toolSelectSchema.classList.add('active');
    toolSelectMeta.classList.remove('active');
    schemaToolPanel.classList.remove('hidden');
    metaToolPanel.classList.add('hidden');
    metaScoreArea.classList.add('hidden');
    markupCodeBlock.textContent = '// Output will appear here after clicking generate...';
  });

  toolSelectMeta.addEventListener('click', () => {
    toolSelectMeta.classList.add('active');
    toolSelectSchema.classList.remove('active');
    metaToolPanel.classList.remove('hidden');
    schemaToolPanel.classList.add('hidden');
    metaScoreArea.classList.add('hidden');
    markupCodeBlock.textContent = '// Output will appear here after clicking generate...';
  });

  // Schema generation
  const generateSchemaBtn = document.getElementById('generate-schema-btn');
  const schemaTypeSelect = document.getElementById('schema-type');
  const schemaTitleInput = document.getElementById('schema-title');
  const schemaUrlInput = document.getElementById('schema-url');
  const schemaDescInput = document.getElementById('schema-desc');

  generateSchemaBtn.addEventListener('click', async () => {
    const schemaType = schemaTypeSelect.value;
    const title = schemaTitleInput.value.trim();
    const url = schemaUrlInput.value.trim();
    const description = schemaDescInput.value.trim();
    metaScoreArea.classList.add('hidden');

    const faqRows = document.querySelectorAll('.faq-row');
    const faqs = [];
    faqRows.forEach(row => {
      const q = row.querySelector('.faq-q').value.trim();
      const a = row.querySelector('.faq-a').value.trim();
      if (q && a) {
        faqs.push({ question: q, answer: a });
      }
    });

    try {
      const response = await fetch('/api/schema', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          schema_type: schemaType,
          title: title,
          url: url,
          description: description,
          faqs: faqs
        })
      });

      const resData = await response.json();
      if (resData.success) {
        markupCodeBlock.textContent = resData.json_ld;
      } else {
        markupCodeBlock.textContent = '// Schema generation failed.';
      }
    } catch (err) {
      console.error(err);
      markupCodeBlock.textContent = '// Error connecting to Schema API.';
    }
  });

  // Meta tag generation
  const generateMetaBtn = document.getElementById('generate-meta-btn');
  const metaKeywordInput = document.getElementById('meta-keyword');
  const metaUrlInput = document.getElementById('meta-url');
  const metaSiteNameInput = document.getElementById('meta-site-name');
  const metaAuthorInput = document.getElementById('meta-author');

  generateMetaBtn.addEventListener('click', async () => {
    const keyword = metaKeywordInput.value.trim();
    const url = metaUrlInput.value.trim();
    const siteName = metaSiteNameInput.value.trim();
    const author = metaAuthorInput.value.trim();

    if (!keyword) {
      alert('Focus keyword is required to generate meta tags.');
      return;
    }

    try {
      const response = await fetch('/api/meta', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          keyword: keyword,
          url: url || "https://example.com",
          site_name: siteName || "Your Website",
          author: author || ""
        })
      });

      const resData = await response.json();
      if (resData.success) {
        markupCodeBlock.textContent = resData.html_snippet;
        
        // Show quality scoring area
        metaScoreArea.classList.remove('hidden');
        metaScoreVal.textContent = `${resData.quality_score}/100`;
        
        // Reset classes
        metaScoreVal.className = 'badge';
        if (resData.quality_score >= 80) metaScoreVal.classList.add('badge-good');
        else if (resData.quality_score >= 50) metaScoreVal.classList.add('badge-warn');
        else metaScoreVal.classList.add('badge-bad');

        // Render recommendations
        metaRecList.innerHTML = '';
        if (resData.recommendations && resData.recommendations.length > 0) {
          resData.recommendations.forEach(rec => {
            const li = document.createElement('li');
            li.textContent = rec;
            metaRecList.appendChild(li);
          });
        } else {
          metaRecList.innerHTML = '<li>All meta tags are perfectly optimized!</li>';
        }
      } else {
        markupCodeBlock.textContent = '// Meta tags generation failed.';
        metaScoreArea.classList.add('hidden');
      }
    } catch (err) {
      console.error(err);
      markupCodeBlock.textContent = '// Error connecting to Meta API.';
      metaScoreArea.classList.add('hidden');
    }
  });

  // Copy to Clipboard
  copyMarkupBtn.addEventListener('click', () => {
    const code = markupCodeBlock.textContent;
    navigator.clipboard.writeText(code).then(() => {
      const oldText = copyMarkupBtn.innerHTML;
      copyMarkupBtn.innerHTML = '<i class="fa-solid fa-check"></i> Copied!';
      setTimeout(() => {
        copyMarkupBtn.innerHTML = oldText;
      }, 2000);
    });
  });
});
