document.addEventListener("DOMContentLoaded", () => {
    let mode = 'calibration'; // 'calibration' or 'normal'
    
    const btnCalibrate = document.getElementById('btn-calibrate');
    const btnNormal = document.getElementById('btn-normal');
    const btnReset = document.getElementById('btn-reset');
    const statusText = document.getElementById('status-text');
    const logPanel = document.getElementById('log-panel');
    const cameraFeed = document.getElementById('camera-feed');

    function logMessage(msg) {
        const p = document.createElement('p');
        p.textContent = `> ${msg}`;
        logPanel.appendChild(p);
        logPanel.scrollTop = logPanel.scrollHeight;
    }

    btnCalibrate.addEventListener('click', () => {
        mode = 'calibration';
        btnCalibrate.classList.add('active');
        btnNormal.classList.remove('active');
        statusText.textContent = "Mode: Calibration";
        logMessage("Switched to Calibration Mode.");
    });

    btnNormal.addEventListener('click', () => {
        mode = 'normal';
        btnNormal.classList.add('active');
        btnCalibrate.classList.remove('active');
        statusText.textContent = "Mode: Normal | Click anywhere to move";
        logMessage("Switched to Normal Mode.");
    });

    btnReset.addEventListener('click', () => {
        fetch('/reset_calibration', { method: 'POST' })
        .then(res => res.json())
        .then(data => {
            logMessage(data.status);
            statusText.textContent = "Mode: Calibration | Points needed: 9";
            btnCalibrate.click();
        });
    });

    cameraFeed.addEventListener('click', (e) => {
        // Calculate (u, v) based on the image's actual displayed bounds
        const rect = cameraFeed.getBoundingClientRect();
        // Scale clicks if image is resized via CSS
        const scaleX = cameraFeed.naturalWidth / rect.width;
        const scaleY = cameraFeed.naturalHeight / rect.height;
        
        const u = Math.round((e.clientX - rect.left) * scaleX);
        const v = Math.round((e.clientY - rect.top) * scaleY);

        if (mode === 'calibration') {
            fetch('/calibrate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ u: u, v: v })
            })
            .then(res => res.json())
            .then(data => {
                logMessage(`Point (${u}, ${v}) -> ${data.status}`);
                if (data.points_left !== undefined) {
                    statusText.textContent = `Mode: Calibration | Points left: ${data.points_left}`;
                }
                if (data.points_left === 0) {
                    btnNormal.click(); // Auto switch to normal mode when done
                }
            });
        } 
        else if (mode === 'normal') {
            logMessage(`Commanding move to pixel (${u}, ${v})...`);
            fetch('/move', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ u: u, v: v })
            })
            .then(res => {
                if (!res.ok) return res.json().then(err => { throw new Error(err.error) });
                return res.json();
            })
            .then(data => {
                logMessage(`Success! Robot moving to X: ${data.target.X}, Y: ${data.target.Y}`);
            })
            .catch(error => {
                logMessage(`❌ ERROR: ${error.message}`);
            });
        }
    });
});