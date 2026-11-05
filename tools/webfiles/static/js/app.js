/* 私有云盘 - 前端脚本 */

// 全局变量
let currentPath = '';
let currentFiles = [];
let token = localStorage.getItem('token');
let currentUser = null;

// API 请求封装
async function apiRequest(url, options = {}) {
    const headers = {
        'Authorization': `Bearer ${token}`
    };

    if (options.body && !(options.body instanceof FormData)) {
        headers['Content-Type'] = 'application/json';
    }

    const response = await fetch(url, {
        ...options,
        headers: {
            ...headers,
            ...options.headers
        }
    });

    if (response.status === 401) {
        logout();
        throw new Error('登录已过期');
    }

    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.detail || '请求失败');
    }
    return data;
}

// 登录
async function login() {
    const username = document.getElementById('username').value.trim();
    const password = document.getElementById('password').value;

    if (!username || !password) {
        showError('请输入用户名和密码');
        return;
    }

    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });

        const data = await response.json();

        if (!response.ok) {
            showError(data.detail || '登录失败');
            return;
        }

        token = data.access_token;
        localStorage.setItem('token', token);
        localStorage.setItem('username', username);
        window.location.href = '/index';
    } catch (error) {
        showError(error.message);
    }
}

// 注销
function logout() {
    token = null;
    currentUser = null;
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    localStorage.removeItem('init_admin_done');
    window.location.href = '/';
}

// 获取文件列表
async function loadFiles(path = '') {
    currentPath = path;
    showLoading(true);

    try {
        const data = await apiRequest(`/api/files?path=${encodeURIComponent(path)}`);
        currentFiles = data.items;
        renderFileList(data);
    } catch (error) {
        showToast(error.message, 'error');
    } finally {
        showLoading(false);
    }
}

// 渲染文件列表
function renderFileList(data) {
    const tbody = document.getElementById('fileListBody');
    if (!tbody) return;

    // 更新面包屑
    updateBreadcrumb(data.current_path, data.parent_path);

    // 清空列表
    tbody.innerHTML = '';

    if (data.items.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="empty-state">
                    <p>该目录为空</p>
                </td>
            </tr>
        `;
        return;
    }

    // 渲染文件列表
    data.items.forEach(file => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td><input type="checkbox" class="file-checkbox" data-path="${file.path}" data-is-folder="${file.is_folder}"></td>
            <td>
                <div class="file-name">
                    ${file.is_folder ?
                        '<span class="folder-icon">📁</span>' :
                        '<span>📄</span>'
                    }
                    ${file.is_folder ?
                        `<a href="javascript:void(0)" onclick="loadFiles('${file.path}')">${file.name}</a>` :
                        `<a href="javascript:void(0)" onclick="downloadFile('${file.path}')">${file.name}</a>`
                    }
                </div>
            </td>
            <td>${file.is_folder ? '-' : formatFileSize(file.size)}</td>
            <td>${file.modified_time}</td>
            <td>
                ${!file.is_folder ? `<button class="btn btn-download" onclick="downloadFile('${file.path}')">下载</button>` : ''}
                <button class="btn btn-delete" onclick="deleteFile('${file.path}')">删除</button>
            </td>
        `;
        tbody.appendChild(row);
    });

    // 更新选择状态
    updateSelection();
}

// 更新面包屑导航
function updateBreadcrumb(currentPath, parentPath) {
    const breadcrumb = document.getElementById('breadcrumb');
    if (!breadcrumb) return;

    let html = '<a href="javascript:void(0)" onclick="loadFiles(\'\')">根目录</a>';

    if (currentPath) {
        const parts = currentPath.split('/');
        let pathSoFar = '';
        parts.forEach((part, index) => {
            pathSoFar += (index > 0 ? '/' : '') + part;
            if (index === parts.length - 1) {
                html += ` <span>/</span> <span>${part}</span>`;
            } else {
                html += ` <span>/</span> <a href="javascript:void(0)" onclick="loadFiles('${pathSoFar}')">${part}</a>`;
            }
        });
    }

    breadcrumb.innerHTML = html;
}

// 上传文件
async function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('path', currentPath);

    try {
        await apiRequest('/api/files/upload', {
            method: 'POST',
            body: formData
        });
        showToast('文件上传成功', 'success');
        loadFiles(currentPath);
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// 下载文件
function downloadFile(path) {
    const link = document.createElement('a');
    link.href = `/api/files/download/${path}`;
    link.download = path.split('/').pop();
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// 删除文件
async function deleteFile(path) {
    if (!confirm('确定要删除吗？此操作不可撤销。')) {
        return;
    }

    try {
        await apiRequest(`/api/files/${path}`, {
            method: 'DELETE'
        });
        showToast('删除成功', 'success');
        loadFiles(currentPath);
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// 创建文件夹
async function createFolder() {
    const folderName = prompt('请输入文件夹名称：');
    if (!folderName || !folderName.trim()) return;

    try {
        const formData = new FormData();
        formData.append('path', currentPath);
        formData.append('folder_name', folderName.trim());

        await apiRequest('/api/files/folder', {
            method: 'POST',
            body: formData
        });
        showToast('文件夹创建成功', 'success');
        loadFiles(currentPath);
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// 创建新管理员（init_admin 专用）
async function createFirstAdmin() {
    const username = document.getElementById('newAdminUsername').value.trim();
    const password = document.getElementById('newAdminPassword').value;
    const confirmPassword = document.getElementById('newAdminConfirmPassword').value;

    if (!username || !password) {
        showToast('请填写用户名和密码', 'error');
        return;
    }

    if (password !== confirmPassword) {
        showToast('两次密码输入不一致', 'error');
        return;
    }

    if (password.length < 6) {
        showToast('密码长度至少6位', 'error');
        return;
    }

    try {
        await apiRequest('/api/auth/register', {
            method: 'POST',
            body: JSON.stringify({ username, password })
        });
        showToast('管理员创建成功，请使用新账户登录', 'success');
        localStorage.setItem('init_admin_done', 'true');

        // 关闭弹窗，自动登出并跳转登录页
        closeSetupModal();
        setTimeout(() => {
            logout();
        }, 1500);
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// 跳过创建（不推荐）
function skipSetup() {
    if (confirm('确定要跳过吗？建议创建新管理员账户以确保账户安全。')) {
        localStorage.setItem('init_admin_done', 'true');
        closeSetupModal();
    }
}

// 打开初始化设置弹窗
function openSetupModal() {
    document.getElementById('setupModal').classList.add('active');
}

// 关闭初始化设置弹窗
function closeSetupModal() {
    document.getElementById('setupModal').classList.remove('active');
}

// 返回上级目录
function goBack() {
    if (currentPath) {
        const parts = currentPath.split('/');
        parts.pop();
        loadFiles(parts.join('/'));
    }
}

// 选中所有文件
function selectAll() {
    const checkboxes = document.querySelectorAll('.file-checkbox');
    const selectAllCheckbox = document.getElementById('selectAll');
    checkboxes.forEach(cb => {
        cb.checked = selectAllCheckbox.checked;
    });
    updateSelection();
}

// 更新选择状态
function updateSelection() {
    const checkboxes = document.querySelectorAll('.file-checkbox:checked');
    const selectedCount = checkboxes.length;
    const selectedContainer = document.getElementById('selectedCount');
    if (selectedContainer) {
        selectedContainer.textContent = `已选择 ${selectedCount} 项`;
    }
}

// 批量下载
async function batchDownload() {
    const checkboxes = document.querySelectorAll('.file-checkbox:checked');
    if (checkboxes.length === 0) {
        showToast('请选择要下载的文件', 'error');
        return;
    }

    for (const cb of checkboxes) {
        const path = cb.dataset.path;
        const isFolder = cb.dataset.isFolder === 'true';
        if (!isFolder) {
            downloadFile(path);
        }
    }
    showToast('开始下载...', 'success');
}

// 批量删除
async function batchDelete() {
    const checkboxes = document.querySelectorAll('.file-checkbox:checked');
    if (checkboxes.length === 0) {
        showToast('请选择要删除的文件', 'error');
        return;
    }

    if (!confirm(`确定要删除选中的 ${checkboxes.length} 个项目吗？`)) {
        return;
    }

    let successCount = 0;
    let failCount = 0;

    for (const cb of checkboxes) {
        const path = cb.dataset.path;
        try {
            await apiRequest(`/api/files/${path}`, {
                method: 'DELETE'
            });
            successCount++;
        } catch (e) {
            failCount++;
        }
    }

    if (failCount > 0) {
        showToast(`删除完成：成功 ${successCount}，失败 ${failCount}`, 'error');
    } else {
        showToast(`已删除 ${successCount} 个项目`, 'success');
    }
    loadFiles(currentPath);
}

// 格式化文件大小
function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return (bytes / Math.pow(k, i)).toFixed(1) + ' ' + sizes[i];
}

// 显示加载状态
function showLoading(show) {
    const loading = document.getElementById('loading');
    if (loading) {
        loading.style.display = show ? 'block' : 'none';
    }
}

// 显示错误信息
function showError(message) {
    const errorDiv = document.getElementById('errorMsg');
    if (errorDiv) {
        errorDiv.textContent = message;
        errorDiv.style.display = 'block';
        setTimeout(() => {
            errorDiv.style.display = 'none';
        }, 3000);
    }
}

// 显示 Toast 提示
function showToast(message, type = 'success') {
    let toast = document.querySelector('.toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.className = 'toast';
        document.body.appendChild(toast);
    }

    toast.textContent = message;
    toast.className = `toast ${type} show`;

    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// 打开上传弹窗
function openUploadModal() {
    document.getElementById('uploadModal').classList.add('active');
}

// 关闭上传弹窗
function closeUploadModal() {
    document.getElementById('uploadModal').classList.remove('active');
}

// 处理文件选择
function handleFileSelect(files) {
    if (files.length === 0) return;

    const fileInput = document.getElementById('fileInput');
    const selectedFilesDiv = document.getElementById('selectedFiles');

    fileInput.files = files;

    // 显示选中的文件
    selectedFilesDiv.innerHTML = '';
    for (const file of files) {
        const div = document.createElement('div');
        div.textContent = `${file.name} (${formatFileSize(file.size)})`;
        selectedFilesDiv.appendChild(div);
    }

    // 显示进度条
    document.getElementById('uploadProgress').style.display = 'block';
    document.getElementById('progressFill').style.width = '0%';
}

// 上传选中的文件
async function doUpload() {
    const fileInput = document.getElementById('fileInput');
    if (fileInput.files.length === 0) {
        showToast('请选择文件', 'error');
        return;
    }

    let uploaded = 0;
    const total = fileInput.files.length;

    for (const file of fileInput.files) {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('path', currentPath);

        try {
            await apiRequest('/api/files/upload', {
                method: 'POST',
                body: formData
            });
            uploaded++;
            const percent = Math.round((uploaded / total) * 100);
            document.getElementById('progressFill').style.width = `${percent}%`;
        } catch (error) {
            showToast(`上传失败: ${file.name}`, 'error');
        }
    }

    showToast(`上传完成：${uploaded}/${total}`, 'success');
    closeUploadModal();
    loadFiles(currentPath);
}

// 获取用户信息
async function loadUserInfo() {
    try {
        const user = await apiRequest('/api/auth/me');
        currentUser = user;
        const userNameSpan = document.getElementById('userName');
        if (userNameSpan) {
            userNameSpan.textContent = user.username;
        }

        // 如果是 init_admin 且未完成设置，强制显示设置弹窗
        if (user.role === 'init_admin' && localStorage.getItem('init_admin_done') !== 'true') {
            openSetupModal();
        }
    } catch (error) {
        console.error('获取用户信息失败:', error);
    }
}

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    // 检查登录状态
    if (!token && window.location.pathname !== '/') {
        window.location.href = '/';
        return;
    }

    // 加载文件列表
    if (token && window.location.pathname === '/index') {
        loadUserInfo();
        loadFiles('');
    }

    // 登录页面回车事件
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', (e) => {
            e.preventDefault();
            login();
        });
    }

    // 上传弹窗拖拽
    const uploadArea = document.getElementById('uploadArea');
    if (uploadArea) {
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });

        uploadArea.addEventListener('dragleave', () => {
            uploadArea.classList.remove('dragover');
        });

        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            handleFileSelect(e.dataTransfer.files);
        });

        uploadArea.addEventListener('click', () => {
            document.getElementById('fileInput').click();
        });
    }

    // 文件选择
    const fileInput = document.getElementById('fileInput');
    if (fileInput) {
        fileInput.addEventListener('change', () => {
            handleFileSelect(fileInput.files);
        });
    }
});