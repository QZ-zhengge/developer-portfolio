let jwtToken = null;
let orderId = null;
let currentAgentId = null;
let countdownTimer = null;
let provincesData = [];

const authView = document.getElementById('auth-view');
const mainView = document.getElementById('main-view');
const loginForm = document.getElementById('login-form');
const loginPhoneInput = document.getElementById('login-phone');
const loginCodeInput = document.getElementById('login-code');
const sendCodeBtn = document.getElementById('send-code-btn');
const orderBtn = document.getElementById('order-btn');
const paymentModal = document.getElementById('payment-modal');
const matchModal = document.getElementById('match-modal');
const successModal = document.getElementById('success-modal');
const logoutBtn = document.getElementById('logout-btn');
const userNameSpan = document.getElementById('user-name');
const confirmPayBtn = document.getElementById('confirm-pay-btn');
const qrcodeArea = document.getElementById('qrcode-area');
const regionModal = document.getElementById('region-modal');
const provinceSelect = document.getElementById('province-select');
const confirmRegionBtn = document.getElementById('confirm-region-btn');
const ordersCard = document.getElementById('orders-card');
const orderCard = document.getElementById('order-card');
const backToOrder = document.getElementById('back-to-order');
const successOkBtn = document.getElementById('success-ok-btn');

function showMessage(msg, isError = true) {
    const el = document.getElementById('auth-message');
    if (el) {
        el.innerText = msg;
        el.style.color = isError ? '#ff4757' : '#2ed573';
        el.style.opacity = '1';
        el.className = 'message ' + (isError ? 'error' : 'success');
        setTimeout(() => {
            el.style.opacity = '0';
            setTimeout(() => { el.innerText = ''; el.className = 'message'; }, 300);
        }, 3000);
    }
}

function delay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// 加载省份列表
async function loadProvinces() {
    try {
        const res = await fetch('/api/provinces');
        const data = await res.json();
        if (data.provinces) {
            provincesData = data.provinces;
            provinceSelect.innerHTML = '<option value="">请选择省份</option>';
            data.provinces.forEach(p => {
                provinceSelect.innerHTML += `<option value="${p.id}">${p.name}</option>`;
            });
        }
    } catch (e) {
        console.error('加载省份失败', e);
    }
}

// 发送验证码
sendCodeBtn.onclick = async () => {
    const phone = loginPhoneInput.value.trim();
    if (!phone || phone.length !== 11) {
        showMessage('请输入正确的11位手机号', true);
        return;
    }

    sendCodeBtn.disabled = true;
    sendCodeBtn.classList.add('countdown');
    let seconds = 60;
    sendCodeBtn.innerText = `${seconds}s后重试`;

    countdownTimer = setInterval(() => {
        seconds--;
        if (seconds <= 0) {
            clearInterval(countdownTimer);
            sendCodeBtn.disabled = false;
            sendCodeBtn.classList.remove('countdown');
            sendCodeBtn.innerText = '获取验证码';
        } else {
            sendCodeBtn.innerText = `${seconds}s后重试`;
        }
    }, 1000);

    try {
        const res = await fetch('/api/send_code', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ phone })
        });
        const data = await res.json();
        if (res.ok) {
            showMessage('验证码已发送', false);
            if (data.code) {
                console.log('验证码:', data.code);
            }
        } else {
            showMessage(data.detail || '发送失败');
            clearInterval(countdownTimer);
            sendCodeBtn.disabled = false;
            sendCodeBtn.classList.remove('countdown');
            sendCodeBtn.innerText = '获取验证码';
        }
    } catch (err) {
        showMessage('网络错误');
        clearInterval(countdownTimer);
        sendCodeBtn.disabled = false;
        sendCodeBtn.classList.remove('countdown');
        sendCodeBtn.innerText = '获取验证码';
    }
};

// 登录
loginForm.onsubmit = async (e) => {
    e.preventDefault();
    const phone = loginPhoneInput.value.trim();
    const code = loginCodeInput.value.trim();

    if (!phone || phone.length !== 11) {
        showMessage('请输入正确的11位手机号');
        return;
    }
    if (!code || code.length !== 6) {
        showMessage('请输入6位验证码');
        return;
    }

    try {
        const res = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ phone, code })
        });
        const data = await res.json();
        if (res.ok) {
            jwtToken = data.access_token;
            localStorage.setItem('token', jwtToken);
            userNameSpan.innerText = data.username || '用户';
            showView('main');
            loadProvinces();
        } else {
            showMessage(data.detail || '登录失败');
        }
    } catch (err) {
        showMessage('网络错误');
    }
};

// 退出
logoutBtn.onclick = () => {
    localStorage.removeItem('token');
    jwtToken = null;
    loginForm.reset();
    showView('auth');
};

function showView(view) {
    if (view === 'auth') {
        authView.classList.add('active');
        mainView.classList.remove('active');
    } else {
        authView.classList.remove('active');
        mainView.classList.add('active');
    }
}

orderBtn.onclick = () => {
    provinceSelect.value = '';
    regionModal.style.display = 'flex';
    setTimeout(() => regionModal.querySelector('.modal-content').classList.add('show'), 10);
};

backToOrder.onclick = () => {
    ordersCard.style.display = 'none';
    orderCard.style.display = 'block';
};

confirmRegionBtn.onclick = async () => {
    const provinceId = provinceSelect.value;
    if (!provinceId) {
        alert('请选择省份');
        return;
    }

    closeModal(regionModal);
    try {
        const res = await fetch('/api/order', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${jwtToken}`, 'Content-Type': 'application/json' },
            body: JSON.stringify({ province_id: parseInt(provinceId) })
        });
        const data = await res.json();
        if (res.ok) {
            orderId = data.order_id;
            startMatching();
        } else {
            alert('下单失败：' + (data.detail || '未知错误'));
        }
    } catch (e) {
        alert('网络错误');
    }
};

async function startMatching() {
    matchModal.style.display = 'flex';
    setTimeout(() => matchModal.querySelector('.modal-content').classList.add('show'), 10);

    for (let step = 1; step <= 3; step++) {
        const stepDiv = document.getElementById(`step${step}`);
        const stepText = stepDiv.querySelector('.step-text');
        const stepAvatar = stepDiv.querySelector('.step-avatar');
        const stepStatus = stepDiv.querySelector('.step-status');
        stepText.innerText = '匹配中...';
        stepStatus.innerText = '';
        stepDiv.classList.add('active');
        stepDiv.classList.remove('success', 'error');

        try {
            const res = await fetch('/api/match/step', {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${jwtToken}`, 'Content-Type': 'application/json' },
                body: JSON.stringify({ step })
            });
            const data = await res.json();

            if (data.matched) {
                stepAvatar.innerText = data.avatar || '👨‍💼';
                if (data.real) {
                    if (step === 3) {
                        stepText.innerText = `匹配成功: ${data.name}`;
                        stepStatus.innerText = '✓ 在线';
                        stepStatus.className = 'step-status online';
                        stepDiv.classList.add('success');
                        currentAgentId = data.agent_id;
                        orderId = data.order_id;
                    } else {
                        stepText.innerText = `${data.name} (忙碌中)`;
                        stepStatus.innerText = '⏳ 忙碌';
                        stepStatus.className = 'step-status busy';
                        stepDiv.classList.add('success');
                    }
                } else {
                    stepText.innerText = `${data.name}`;
                    stepStatus.innerText = data.status === 'busy' ? '⏳ 忙碌' : '✓ 在线';
                    stepStatus.className = `step-status ${data.status}`;
                    stepDiv.classList.add('success');
                }
            } else {
                stepText.innerText = data.message || '匹配失败';
                stepStatus.innerText = '✗';
                stepStatus.className = 'step-status error';
                stepDiv.classList.add('error');
                await delay(1500);
                closeModal(matchModal);
                return;
            }
        } catch (err) {
            stepText.innerText = '错误';
            stepDiv.classList.add('error');
        }
        await delay(step === 2 ? 1200 : 1000);
    }

    await delay(500);
    closeModal(matchModal);
    setTimeout(() => {
        paymentModal.style.display = 'flex';
        setTimeout(() => paymentModal.querySelector('.modal-content').classList.add('show'), 10);
    }, 300);
}

document.getElementById('pay-wechat').onclick = () => showQRCode('wechat');
document.getElementById('pay-alipay').onclick = () => showQRCode('alipay');

async function showQRCode(method) {
    const res = await fetch(`/api/pay/qrcode/${method}`);
    const data = await res.json();
    if (res.ok) {
        qrcodeArea.innerHTML = `
            <div class="qrcode-wrapper">
                <img src="${data.qrcode_url}" class="qrcode-img" alt="收款码">
                <p class="qrcode-tip">请扫码支付 <span class="price">¥99</span></p>
            </div>`;
        confirmPayBtn.style.display = 'block';
    } else {
        qrcodeArea.innerHTML = '<p>获取二维码失败</p>';
    }
}

confirmPayBtn.onclick = async () => {
    if (!orderId) {
        alert('订单信息丢失，请重新下单');
        return;
    }
    try {
        const res = await fetch('/api/payment/confirm', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${jwtToken}`, 'Content-Type': 'application/json' },
            body: JSON.stringify({ order_id: orderId })
        });
        const data = await res.json();
        if (res.ok) {
            closeModal(paymentModal);
            qrcodeArea.innerHTML = '';
            confirmPayBtn.style.display = 'none';
            showSuccessWithAgent();
        } else {
            alert('支付确认失败：' + (data.detail || '未知错误'));
        }
    } catch (e) {
        alert('网络错误');
    }
};

async function showSuccessWithAgent() {
    if (currentAgentId) {
        try {
            const res = await fetch(`/api/agent/wechat_qr/${currentAgentId}`, {
                headers: { 'Authorization': `Bearer ${jwtToken}` }
            });
            const data = await res.json();
            if (res.ok) {
                document.getElementById('agent-info').style.display = 'block';
                if (data.wechat_qr) {
                    document.getElementById('agent-qrcode').innerHTML =
                        `<img src="${data.wechat_qr}" class="agent-qr-img" alt="客服微信">`;
                } else {
                    document.getElementById('agent-qrcode').innerHTML =
                        `<p class="no-qrcode">暂无二维码<br>客服ID: ${data.wechat_id || '无'}</p>`;
                }
            }
        } catch (e) {
            console.error('获取客服信息失败', e);
        }
    }

    successModal.style.display = 'flex';
    setTimeout(() => successModal.querySelector('.modal-content').classList.add('show'), 10);
}

successOkBtn.onclick = () => {
    closeModal(successModal);
    currentAgentId = null;
    orderId = null;
};

function closeModal(modal) {
    modal.querySelector('.modal-content').classList.remove('show');
    setTimeout(() => {
        modal.style.display = 'none';
    }, 300);
}

document.querySelectorAll('.close').forEach(btn => {
    btn.onclick = () => {
        closeModal(btn.closest('.modal'));
    };
});

loginPhoneInput.oninput = (e) => {
    e.target.value = e.target.value.replace(/\D/g, '');
};

loginCodeInput.oninput = (e) => {
    e.target.value = e.target.value.replace(/\D/g, '');
};

window.onload = () => {
    const token = localStorage.getItem('token');
    if (token) {
        jwtToken = token;
        try {
            const payload = JSON.parse(atob(token.split('.')[1]));
            userNameSpan.innerText = payload.username || '用户';
            showView('main');
            loadProvinces();
        } catch (e) {
            localStorage.removeItem('token');
            showView('auth');
        }
    } else {
        showView('auth');
    }
};