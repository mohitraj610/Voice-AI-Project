// Generate session ID
const sessionId = Math.random().toString(36).substring(2, 15);

// DOM Elements
const recordBtn = document.getElementById('record-btn');
const voiceStatus = document.getElementById('voice-status');
const simulateSelect = document.getElementById('simulate-prompt');
const btnSubmitSimulate = document.getElementById('btn-submit-simulate');
const textInput = document.getElementById('text-input');
const sendBtn = document.getElementById('send-btn');
const audioResponseContainer = document.getElementById('audio-response-container');
const audioPlayer = document.getElementById('audio-player');
const reasoningLogs = document.getElementById('reasoning-logs');
const queueTbody = document.getElementById('queue-tbody');
const btnRefreshQueue = document.getElementById('btn-refresh-queue');
const metricsGrid = document.getElementById('metrics-grid');

let mediaRecorder;
let audioChunks = [];
let isRecording = false;

// Tab switcher
function switchTab(tab) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
    
    if (tab === 'voice') {
        document.querySelector('[onclick="switchTab(\'voice\')"]').classList.add('active');
        document.getElementById('voice-tab').classList.add('active');
    } else {
        document.querySelector('[onclick="switchTab(\'text\')"]').classList.add('active');
        document.getElementById('text-tab').classList.add('active');
    }
}

// Log utility
function addLog(type, text) {
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    
    let prefix = '';
    if (type === 'reasoning') prefix = '🧠 [Reasoning] ';
    if (type === 'tool') prefix = '🔧 [MCP Tool] ';
    if (type === 'result') prefix = '✅ [Output] ';
    if (type === 'system') prefix = '💻 [System] ';
    
    entry.textContent = `${prefix}${text}`;
    reasoningLogs.appendChild(entry);
    reasoningLogs.scrollTop = reasoningLogs.scrollHeight;
}

// Send Chat Message (Text Input)
async function sendChatMessage(message) {
    addLog('system', `Sending prompt: "${message}"`);
    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: sessionId,
                message: message,
                voice_response: true
            })
        });
        
        const data = await response.json();
        if (response.ok) {
            // Print reasoning trace
            data.reasoning_steps.forEach(step => {
                if (step.includes('Triggering MCP tool')) {
                    addLog('tool', step);
                } else {
                    addLog('reasoning', step);
                }
            });
            
            addLog('result', data.response);
            
            if (data.audio_url) {
                audioPlayer.src = data.audio_url;
                audioResponseContainer.style.display = 'block';
                audioPlayer.play();
                addLog('system', 'Playing synthesized speech response.');
            }
        } else {
            addLog('system', `Error: ${data.detail}`);
        }
    } catch (e) {
        addLog('system', `Network Error: ${e.message}`);
    }
    refreshQueue();
    refreshMetrics();
}

// Simulated Microphone / Voice submission
btnSubmitSimulate.addEventListener('click', () => {
    const text = simulateSelect.value;
    sendChatMessage(text);
});

// Real voice recording attempt (falls back to mock if no microphone permissions)
recordBtn.addEventListener('click', async () => {
    if (!isRecording) {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream);
            audioChunks = [];
            
            mediaRecorder.ondataavailable = event => {
                audioChunks.push(event.data);
            };
            
            mediaRecorder.onstop = async () => {
                const audioBlob = new Blob(audioChunks, { type: 'audio/wav' });
                voiceStatus.textContent = "Processing speech...";
                addLog('system', 'Uploading recorded audio file...');
                
                const formData = new FormData();
                formData.append('session_id', sessionId);
                formData.append('file', audioBlob, 'recording.wav');
                formData.append('text_hint', simulateSelect.value); // Fallback text hint
                
                try {
                    const response = await fetch('/api/voice/process', {
                        method: 'POST',
                        body: formData
                    });
                    const data = await response.json();
                    
                    if (response.ok) {
                        addLog('system', `STT Transcribed: "${data.transcribed_text}"`);
                        data.reasoning_steps.forEach(step => addLog('reasoning', step));
                        addLog('result', data.response);
                        
                        if (data.audio_url) {
                            audioPlayer.src = data.audio_url;
                            audioResponseContainer.style.display = 'block';
                            audioPlayer.play();
                        }
                    } else {
                        addLog('system', `STT Error: ${data.detail}`);
                    }
                } catch (e) {
                    addLog('system', `STT Upload Failed: ${e.message}`);
                }
                
                voiceStatus.textContent = "Click mic to record or submit simulation query";
                refreshQueue();
                refreshMetrics();
            };
            
            mediaRecorder.start();
            isRecording = true;
            recordBtn.classList.add('recording-active');
            voiceStatus.textContent = "Recording... Click to stop";
            addLog('system', 'Audio recording started.');
        } catch (err) {
            addLog('system', `Microphone access denied or unavailable. Fallback to simulation query!`);
            // Run simulated instead since local dev sandbox environment may block mic access
            const text = simulateSelect.value;
            sendChatMessage(text);
        }
    } else {
        mediaRecorder.stop();
        isRecording = false;
        recordBtn.classList.remove('recording-active');
        addLog('system', 'Audio recording stopped.');
    }
});

// Text Send button
sendBtn.addEventListener('click', () => {
    const val = textInput.value.trim();
    if (val) {
        sendChatMessage(val);
        textInput.value = '';
    }
});

// Refresh Background queue status
async function refreshQueue() {
    try {
        const response = await fetch('/api/queue/status');
        const data = await response.json();
        
        queueTbody.innerHTML = '';
        if (data.jobs.length === 0) {
            queueTbody.innerHTML = `<tr><td colspan="5" class="empty-row">No jobs enqueued yet.</td></tr>`;
            return;
        }
        
        data.jobs.forEach(job => {
            const tr = document.createElement('tr');
            
            const payloadStr = JSON.stringify(job.payload);
            const resultStr = job.result ? JSON.stringify(job.result) : '-';
            
            tr.innerHTML = `
                <td><code>${job.id.substring(0, 8)}...</code></td>
                <td>${job.task_type}</td>
                <td><span class="badge-status ${job.status}">${job.status}</span></td>
                <td><small>${payloadStr}</small></td>
                <td><small>${resultStr}</small></td>
            `;
            queueTbody.appendChild(tr);
        });
    } catch (e) {
        console.error("Queue fetch error:", e);
    }
}

// Refresh metrics grid
async function refreshMetrics() {
    try {
        const response = await fetch('/api/metrics');
        const data = await response.json();
        
        // Retain connection and server cards
        let html = `
            <div class="metric-card">
                <span class="metric-label">DB Connection</span>
                <span class="metric-value">Active (SQLite)</span>
            </div>
            <div class="metric-card">
                <span class="metric-label">MCP Server</span>
                <span class="metric-value">Connected</span>
            </div>
        `;
        
        data.metrics.forEach(m => {
            html += `
                <div class="metric-card">
                    <span class="metric-label">${m.metric_name.replace(/_/g, ' ')}</span>
                    <span class="metric-value">${m.metric_value}</span>
                </div>
            `;
        });
        
        metricsGrid.innerHTML = html;
    } catch (e) {
        console.error("Metrics fetch error:", e);
    }
}

// Initial setup
btnRefreshQueue.addEventListener('click', refreshQueue);
refreshQueue();
refreshMetrics();

// Auto poll queue status every 4 seconds to watch progress live
setInterval(refreshQueue, 4000);
