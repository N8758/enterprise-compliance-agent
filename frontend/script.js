/* =========================================================
   ENTERPRISE COMPLIANCE AGENT
   Shared Frontend JavaScript
   ========================================================= */


/* =========================================================
   1. CONFIGURATION
   ========================================================= */

const API_CONFIG = {

    /*
     * Local development:
     * FastAPI usually runs on:
     * http://127.0.0.1:8000
     *
     * If your frontend is served by FastAPI itself,
     * you can use an empty string instead.
     */

    BASE_URL:
        window.ENTERPRISE_API_URL ||
        "http://127.0.0.1:8000",

    ENDPOINTS: {

        LOGIN:
            "/auth/login",

        REGISTER:
            "/auth/register",

        ME:
            "/auth/me",

        QUERY:
            "/query",

        DOCUMENTS:
            "/documents",

        DOCUMENT_UPLOAD:
            "/ingest",

        AUDIT_LOG:
            "/audit-log",

        AUDIT_SUMMARY:
            "/audit-log/summary",

        TICKETS:
            "/tickets",

        HEALTH:
            "/health"

    }

};


/* =========================================================
   2. STORAGE KEYS
   ========================================================= */

const STORAGE_KEYS = {

    ACCESS_TOKEN:
        "access_token",

    REFRESH_TOKEN:
        "refresh_token",

    USER:
        "enterprise_user",

    ROLE:
        "enterprise_role"

};


/* =========================================================
   3. API URL HELPER
   ========================================================= */

function getApiUrl(endpoint) {

    if (!endpoint) {

        return API_CONFIG.BASE_URL;

    }


    if (
        endpoint.startsWith("http://") ||
        endpoint.startsWith("https://")
    ) {

        return endpoint;

    }


    return (
        API_CONFIG.BASE_URL.replace(/\/$/, "") +
        "/" +
        endpoint.replace(/^\//, "")
    );

}


/* =========================================================
   4. TOKEN MANAGEMENT
   ========================================================= */

function getAccessToken() {

    return (
        localStorage.getItem(
            STORAGE_KEYS.ACCESS_TOKEN
        ) ||
        sessionStorage.getItem(
            STORAGE_KEYS.ACCESS_TOKEN
        ) ||
        null
    );

}


function setAccessToken(
    token,
    remember = true
) {

    if (!token) {

        return;

    }


    if (remember) {

        localStorage.setItem(
            STORAGE_KEYS.ACCESS_TOKEN,
            token
        );

        sessionStorage.removeItem(
            STORAGE_KEYS.ACCESS_TOKEN
        );

    } else {

        sessionStorage.setItem(
            STORAGE_KEYS.ACCESS_TOKEN,
            token
        );

        localStorage.removeItem(
            STORAGE_KEYS.ACCESS_TOKEN
        );

    }

}


function removeAccessToken() {

    localStorage.removeItem(
        STORAGE_KEYS.ACCESS_TOKEN
    );

    sessionStorage.removeItem(
        STORAGE_KEYS.ACCESS_TOKEN
    );

}


function isAuthenticated() {

    return Boolean(
        getAccessToken()
    );

}


/* =========================================================
   5. USER STORAGE
   ========================================================= */

function getCurrentUser() {

    const storedUser =
        localStorage.getItem(
            STORAGE_KEYS.USER
        );


    if (!storedUser) {

        return null;

    }


    try {

        return JSON.parse(
            storedUser
        );

    } catch (error) {

        console.error(
            "Unable to parse stored user:",
            error
        );

        return null;

    }

}


function setCurrentUser(
    user
) {

    if (!user) {

        localStorage.removeItem(
            STORAGE_KEYS.USER
        );

        localStorage.removeItem(
            STORAGE_KEYS.ROLE
        );

        return;

    }


    localStorage.setItem(
        STORAGE_KEYS.USER,
        JSON.stringify(user)
    );


    if (user.role) {

        localStorage.setItem(
            STORAGE_KEYS.ROLE,
            user.role
        );

    }

}


function getCurrentRole() {

    return (
        localStorage.getItem(
            STORAGE_KEYS.ROLE
        ) ||
        getCurrentUser()?.role ||
        null
    );

}


/* =========================================================
   6. AUTHENTICATED FETCH
   ========================================================= */

async function apiRequest(
    endpoint,
    options = {}
) {

    const token =
        getAccessToken();


    const requestOptions = {

        ...options,

        headers: {

            ...(options.headers || {})

        }

    };


    /*
     * Add JSON content type automatically
     * unless browser is sending FormData.
     */

    if (
        options.body &&
        !(options.body instanceof FormData) &&
        !requestOptions.headers[
            "Content-Type"
        ]
    ) {

        requestOptions.headers[
            "Content-Type"
        ] =
            "application/json";

    }


    /*
     * Add JWT authorization header.
     */

    if (token) {

        requestOptions.headers[
            "Authorization"
        ] =
            `Bearer ${token}`;

    }


    const url =
        getApiUrl(endpoint);


    let response;


    try {

        response =
            await fetch(
                url,
                requestOptions
            );

    } catch (error) {

        console.error(
            "API connection error:",
            error
        );


        throw new Error(
            "Unable to connect to the API server."
        );

    }


    /*
     * Unauthorized.
     */

    if (
        response.status === 401
    ) {

        removeAccessToken();

        localStorage.removeItem(
            STORAGE_KEYS.USER
        );

        localStorage.removeItem(
            STORAGE_KEYS.ROLE
        );


        /*
         * Don't redirect if already
         * on the login page.
         */

        if (
            !window.location.pathname
                .toLowerCase()
                .includes(
                    "login"
                )
        ) {

            window.location.href =
                getPagePath(
                    "login.html"
                );

        }


        throw new Error(
            "Your session has expired. Please sign in again."
        );

    }


    /*
     * Forbidden.
     */

    if (
        response.status === 403
    ) {

        throw new Error(
            "You do not have permission to perform this action."
        );

    }


    let data = null;


    const contentType =
        response.headers.get(
            "content-type"
        );


    if (
        contentType &&
        contentType.includes(
            "application/json"
        )
    ) {

        try {

            data =
                await response.json();

        } catch (error) {

            console.warn(
                "Unable to parse JSON response.",
                error
            );

        }

    } else {

        try {

            data =
                await response.text();

        } catch (error) {

            data = null;

        }

    }


    if (
        !response.ok
    ) {

        let message =
            "Request failed.";


        if (
            data &&
            typeof data === "object"
        ) {

            message =
                data.detail ||
                data.message ||
                data.error ||
                message;

        } else if (
            typeof data === "string" &&
            data.trim()
        ) {

            message =
                data;

        }


        const error =
            new Error(
                message
            );


        error.status =
            response.status;


        error.data =
            data;


        throw error;

    }


    return data;

}


/* =========================================================
   7. GET REQUEST
   ========================================================= */

async function apiGet(
    endpoint,
    params = {}
) {

    const query =
        new URLSearchParams();


    Object.entries(
        params
    ).forEach(
        ([key, value]) => {

            if (
                value !== undefined &&
                value !== null &&
                value !== ""
            ) {

                query.append(
                    key,
                    value
                );

            }

        }
    );


    const queryString =
        query.toString();


    const url =
        queryString
            ? `${endpoint}?${queryString}`
            : endpoint;


    return apiRequest(
        url,
        {
            method:
                "GET"
        }
    );

}


/* =========================================================
   8. POST REQUEST
   ========================================================= */

async function apiPost(
    endpoint,
    body = {}
) {

    return apiRequest(
        endpoint,
        {

            method:
                "POST",

            body:
                JSON.stringify(
                    body
                )

        }
    );

}


/* =========================================================
   9. PUT REQUEST
   ========================================================= */

async function apiPut(
    endpoint,
    body = {}
) {

    return apiRequest(
        endpoint,
        {

            method:
                "PUT",

            body:
                JSON.stringify(
                    body
                )

        }
    );

}


/* =========================================================
   10. PATCH REQUEST
   ========================================================= */

async function apiPatch(
    endpoint,
    body = {}
) {

    return apiRequest(
        endpoint,
        {

            method:
                "PATCH",

            body:
                JSON.stringify(
                    body
                )

        }
    );

}


/* =========================================================
   11. DELETE REQUEST
   ========================================================= */

async function apiDelete(
    endpoint
) {

    return apiRequest(
        endpoint,
        {

            method:
                "DELETE"

        }
    );

}


/* =========================================================
   12. FORM DATA REQUEST
   ========================================================= */

async function apiUpload(
    endpoint,
    formData,
    method = "POST"
) {

    return apiRequest(
        endpoint,
        {

            method:
                method,

            body:
                formData

        }
    );

}


/* =========================================================
   13. LOGIN
   ========================================================= */

async function loginUser(
    email,
    password,
    remember = true
) {

    const body = {

        email:
            String(email || "")
                .trim(),

        password:
            String(password || "")

    };


    const response =
        await apiPost(
            API_CONFIG.ENDPOINTS.LOGIN,
            body
        );


    /*
     * Support common FastAPI response formats.
     */

    const token =
        response?.access_token ||
        response?.token ||
        response?.data?.access_token;


    if (!token) {

        throw new Error(
            "Login succeeded but no access token was returned."
        );

    }


    setAccessToken(
        token,
        remember
    );


    const user =
        response?.user ||
        response?.data?.user ||
        null;


    if (user) {

        setCurrentUser(
            user
        );

    }


    return response;

}


/* =========================================================
   14. LOGOUT
   ========================================================= */

function logoutUser() {

    removeAccessToken();


    localStorage.removeItem(
        STORAGE_KEYS.USER
    );

    localStorage.removeItem(
        STORAGE_KEYS.ROLE
    );


    sessionStorage.removeItem(
        STORAGE_KEYS.USER
    );

    sessionStorage.removeItem(
        STORAGE_KEYS.ROLE
    );


    window.location.href =
        getPagePath(
            "login.html"
        );

}


/* =========================================================
   15. GET CURRENT USER FROM API
   ========================================================= */

async function fetchCurrentUser() {

    const response =
        await apiGet(
            API_CONFIG.ENDPOINTS.ME
        );


    const user =
        response?.user ||
        response?.data ||
        response;


    if (user) {

        setCurrentUser(
            user
        );

    }


    return user;

}


/* =========================================================
   16. AUTH GUARD
   ========================================================= */

function requireAuthentication() {

    if (
        !isAuthenticated()
    ) {

        window.location.href =
            getPagePath(
                "login.html"
            );

        return false;

    }


    return true;

}


/* =========================================================
   17. ROLE CHECK
   ========================================================= */

function hasRole(
    allowedRoles
) {

    const role =
        getCurrentRole();


    if (!role) {

        return false;

    }


    if (
        typeof allowedRoles ===
        "string"
    ) {

        return (
            role ===
            allowedRoles
        );

    }


    if (
        Array.isArray(
            allowedRoles
        )
    ) {

        return allowedRoles.includes(
            role
        );

    }


    return false;

}


/* =========================================================
   18. RBAC GUARD
   ========================================================= */

function requireRole(
    allowedRoles
) {

    if (
        !requireAuthentication()
    ) {

        return false;

    }


    if (
        !hasRole(
            allowedRoles
        )
    ) {

        showToast(
            "You do not have permission to access this page.",
            "error"
        );


        setTimeout(
            function () {

                window.location.href =
                    getPagePath(
                        "dashboard.html"
                    );

            },
            1200
        );


        return false;

    }


    return true;

}


/* =========================================================
   19. PATH HELPER
   ========================================================= */

function getPagePath(
    page
) {

    const currentPath =
        window.location.pathname;


    const isInsidePages =
        currentPath
            .includes(
                "/pages/"
            );


    if (
        isInsidePages
    ) {

        return page;

    }


    return `./pages/${page}`;

}


/* =========================================================
   20. NAVIGATION
   ========================================================= */

function navigateTo(
    page
) {

    window.location.href =
        getPagePath(
            page
        );

}


/* =========================================================
   21. ESCAPE HTML
   ========================================================= */

function escapeHtml(
    value
) {

    if (
        value === null ||
        value === undefined
    ) {

        return "";

    }


    return String(
        value
    )
        .replace(
            /&/g,
            "&amp;"
        )
        .replace(
            /</g,
            "&lt;"
        )
        .replace(
            />/g,
            "&gt;"
        )
        .replace(
            /"/g,
            "&quot;"
        )
        .replace(
            /'/g,
            "&#039;"
        );

}


/* =========================================================
   22. FORMAT DATE
   ========================================================= */

function formatDate(
    dateValue,
    options = {}
) {

    if (
        !dateValue
    ) {

        return "—";

    }


    const date =
        new Date(
            dateValue
        );


    if (
        Number.isNaN(
            date.getTime()
        )
    ) {

        return "—";

    }


    const defaultOptions = {

        year:
            "numeric",

        month:
            "short",

        day:
            "numeric",

        hour:
            "2-digit",

        minute:
            "2-digit"

    };


    return date.toLocaleString(
        "en-IN",
        {
            ...defaultOptions,
            ...options
        }
    );

}


/* =========================================================
   23. FORMAT NUMBER
   ========================================================= */

function formatNumber(
    value
) {

    const number =
        Number(
            value
        );


    if (
        Number.isNaN(
            number
        )
    ) {

        return "0";

    }


    return number.toLocaleString(
        "en-IN"
    );

}


/* =========================================================
   24. FORMAT CURRENCY
   ========================================================= */

function formatCurrency(
    value,
    currency = "USD"
) {

    const number =
        Number(
            value
        );


    if (
        Number.isNaN(
            number
        )
    ) {

        return "$0.00";

    }


    return new Intl.NumberFormat(
        "en-US",
        {

            style:
                "currency",

            currency:
                currency,

            maximumFractionDigits:
                4

        }
    ).format(
        number
    );

}


/* =========================================================
   25. FORMAT PERCENTAGE
   ========================================================= */

function formatPercentage(
    value,
    decimals = 1
) {

    const number =
        Number(
            value
        );


    if (
        Number.isNaN(
            number
        )
    ) {

        return "0%";

    }


    /*
     * If API gives 0.87,
     * convert to 87%.
     *
     * If API gives 87,
     * keep it as 87%.
     */

    const percentage =
        number <= 1
            ? number * 100
            : number;


    return (
        percentage.toFixed(
            decimals
        ) +
        "%"
    );

}


/* =========================================================
   26. FORMAT LATENCY
   ========================================================= */

function formatLatency(
    milliseconds
) {

    const value =
        Number(
            milliseconds
        );


    if (
        Number.isNaN(
            value
        )
    ) {

        return "—";

    }


    if (
        value < 1000
    ) {

        return `${Math.round(value)} ms`;

    }


    return `${(
        value / 1000
    ).toFixed(2)} s`;

}


/* =========================================================
   27. DEBOUNCE
   ========================================================= */

function debounce(
    callback,
    delay = 300
) {

    let timeoutId;


    return function (
        ...args
    ) {

        clearTimeout(
            timeoutId
        );


        timeoutId =
            setTimeout(
                function () {

                    callback.apply(
                        this,
                        args
                    );

                },
                delay
            );

    };

}


/* =========================================================
   28. LOADING BUTTON
   ========================================================= */

function setButtonLoading(
    button,
    loading,
    loadingText = "Processing..."
) {

    if (
        !button
    ) {

        return;

    }


    if (
        loading
    ) {

        if (
            !button.dataset.originalText
        ) {

            button.dataset.originalText =
                button.innerHTML;

        }


        button.disabled =
            true;


        button.innerHTML =
            `
                <span class="button-spinner"></span>
                ${escapeHtml(
                    loadingText
                )}
            `;

    } else {

        button.disabled =
            false;


        if (
            button.dataset.originalText
        ) {

            button.innerHTML =
                button.dataset.originalText;

        }

    }

}


/* =========================================================
   29. LOADING SPINNER
   ========================================================= */

function createSpinner(
    text = "Loading..."
) {

    return `
        <div
            class="loading-state"
            style="
                display:flex;
                align-items:center;
                justify-content:center;
                gap:10px;
                padding:30px;
                color:#64748b;
                font-size:12px;
            "
        >

            <span
                class="button-spinner"
                style="
                    width:16px;
                    height:16px;
                    border:2px solid #dbeafe;
                    border-top-color:#2563eb;
                    border-radius:50%;
                    display:inline-block;
                    animation:enterpriseSpin .7s linear infinite;
                "
            ></span>

            ${escapeHtml(
                text
            )}

        </div>
    `;

}


/* =========================================================
   30. TOAST NOTIFICATION
   ========================================================= */

function showToast(
    message,
    type = "info",
    duration = 3500
) {

    let container =
        document.getElementById(
            "toast-container"
        );


    if (
        !container
    ) {

        container =
            document.createElement(
                "div"
            );

        container.id =
            "toast-container";


        container.style.position =
            "fixed";

        container.style.top =
            "20px";

        container.style.right =
            "20px";

        container.style.zIndex =
            "99999";

        container.style.display =
            "flex";

        container.style.flexDirection =
            "column";

        container.style.gap =
            "10px";


        document.body.appendChild(
            container
        );

    }


    const toast =
        document.createElement(
            "div"
        );


    let accent =
        "#2563eb";


    if (
        type === "success"
    ) {

        accent =
            "#16a34a";

    }


    if (
        type === "error"
    ) {

        accent =
            "#dc2626";

    }


    if (
        type === "warning"
    ) {

        accent =
            "#d97706";

    }


    toast.style.cssText = `
        min-width:280px;
        max-width:420px;
        padding:13px 15px;
        background:#ffffff;
        border:1px solid #e2e8f0;
        border-left:4px solid ${accent};
        border-radius:10px;
        box-shadow:0 10px 30px rgba(15,23,42,0.12);
        color:#334155;
        font-size:12px;
        font-weight:500;
        opacity:0;
        transform:translateY(-8px);
        transition:all .2s ease;
    `;


    toast.textContent =
        message;


    container.appendChild(
        toast
    );


    requestAnimationFrame(
        function () {

            toast.style.opacity =
                "1";

            toast.style.transform =
                "translateY(0)";

        }
    );


    setTimeout(
        function () {

            toast.style.opacity =
                "0";

            toast.style.transform =
                "translateY(-8px)";


            setTimeout(
                function () {

                    toast.remove();

                },
                250
            );

        },
        duration
    );

}


/* =========================================================
   31. CONFIRM ACTION
   ========================================================= */

function confirmAction(
    message,
    callback
) {

    const confirmed =
        window.confirm(
            message
        );


    if (
        confirmed &&
        typeof callback ===
        "function"
    ) {

        callback();

    }


    return confirmed;

}


/* =========================================================
   32. SHOW / HIDE ELEMENT
   ========================================================= */

function showElement(
    element
) {

    if (
        typeof element ===
        "string"
    ) {

        element =
            document.querySelector(
                element
            );

    }


    if (
        element
    ) {

        element.classList.remove(
            "hidden"
        );

        element.style.display =
            "";

    }

}


function hideElement(
    element
) {

    if (
        typeof element ===
        "string"
    ) {

        element =
            document.querySelector(
                element
            );

    }


    if (
        element
    ) {

        element.classList.add(
            "hidden"
        );

    }

}


/* =========================================================
   33. MODAL
   ========================================================= */

function openModal(
    modal
) {

    if (
        typeof modal ===
        "string"
    ) {

        modal =
            document.querySelector(
                modal
            );

    }


    if (
        !modal
    ) {

        return;

    }


    modal.classList.remove(
        "hidden"
    );


    modal.style.display =
        "flex";


    document.body.style.overflow =
        "hidden";

}


function closeModal(
    modal
) {

    if (
        typeof modal ===
        "string"
    ) {

        modal =
            document.querySelector(
                modal
            );

    }


    if (
        !modal
    ) {

        return;

    }


    modal.classList.add(
        "hidden"
    );


    modal.style.display =
        "none";


    document.body.style.overflow =
        "";

}


/* =========================================================
   34. MOBILE SIDEBAR
   ========================================================= */

function initializeMobileSidebar() {

    const sidebar =
        document.querySelector(
            ".sidebar"
        );


    const menuButton =
        document.querySelector(
            ".mobile-menu"
        );


    if (
        !sidebar ||
        !menuButton
    ) {

        return;

    }


    menuButton.addEventListener(
        "click",
        function () {

            sidebar.classList.toggle(
                "open"
            );

        }
    );


    document
        .querySelectorAll(
            ".nav-item"
        )
        .forEach(
            function (item) {

                item.addEventListener(
                    "click",
                    function () {

                        if (
                            window.innerWidth <=
                            768
                        ) {

                            sidebar.classList.remove(
                                "open"
                            );

                        }

                    }
                );

            }
        );

}


/* =========================================================
   35. ACTIVE NAVIGATION
   ========================================================= */

function initializeActiveNavigation() {

    const currentPath =
        window.location.pathname
            .split("/")
            .pop()
            .toLowerCase();


    document
        .querySelectorAll(
            ".nav-item"
        )
        .forEach(
            function (item) {

                const href =
                    item
                        .getAttribute(
                            "href"
                        );


                if (
                    !href
                ) {

                    return;

                }


                const page =
                    href
                        .split("/")
                        .pop()
                        .toLowerCase();


                if (
                    page ===
                    currentPath
                ) {

                    item.classList.add(
                        "active"
                    );

                }

            }
        );

}


/* =========================================================
   36. USER UI
   ========================================================= */

function initializeUserUI() {

    const user =
        getCurrentUser();


    if (
        !user
    ) {

        return;

    }


    const name =
        user.full_name ||
        user.name ||
        user.username ||
        user.email ||
        "User";


    const email =
        user.email ||
        "";


    const role =
        user.role ||
        "User";


    const nameElements =
        document.querySelectorAll(
            "[data-user-name]"
        );


    nameElements.forEach(
        function (element) {

            element.textContent =
                name;

        }
    );


    const emailElements =
        document.querySelectorAll(
            "[data-user-email]"
        );


    emailElements.forEach(
        function (element) {

            element.textContent =
                email;

        }
    );


    const roleElements =
        document.querySelectorAll(
            "[data-user-role]"
        );


    roleElements.forEach(
        function (element) {

            element.textContent =
                role;

        }
    );


    const avatarElements =
        document.querySelectorAll(
            "[data-user-avatar]"
        );


    const initials =
        getInitials(
            name
        );


    avatarElements.forEach(
        function (element) {

            element.textContent =
                initials;

        }
    );

}


/* =========================================================
   37. USER INITIALS
   ========================================================= */

function getInitials(
    name
) {

    if (
        !name
    ) {

        return "U";

    }


    const parts =
        String(
            name
        )
            .trim()
            .split(
                /\s+/
            );


    if (
        parts.length === 1
    ) {

        return parts[0]
            .substring(
                0,
                2
            )
            .toUpperCase();

    }


    return (
        parts[0][0] +
        parts[
            parts.length - 1
        ][0]
    ).toUpperCase();

}


/* =========================================================
   38. LOGOUT BUTTONS
   ========================================================= */

function initializeLogoutButtons() {

    document
        .querySelectorAll(
            "[data-logout]"
        )
        .forEach(
            function (button) {

                button.addEventListener(
                    "click",
                    function () {

                        confirmAction(
                            "Are you sure you want to sign out?",
                            logoutUser
                        );

                    }
                );

            }
        );

}


/* =========================================================
   39. PASSWORD VISIBILITY
   ========================================================= */

function initializePasswordToggles() {

    document
        .querySelectorAll(
            "[data-password-toggle]"
        )
        .forEach(
            function (button) {

                button.addEventListener(
                    "click",
                    function () {

                        const targetId =
                            button.dataset
                                .passwordToggle;


                        const input =
                            document.getElementById(
                                targetId
                            );


                        if (
                            !input
                        ) {

                            return;

                        }


                        if (
                            input.type ===
                            "password"
                        ) {

                            input.type =
                                "text";

                            button.textContent =
                                "Hide";

                        } else {

                            input.type =
                                "password";

                            button.textContent =
                                "Show";

                        }

                    }
                );

            }
        );

}


/* =========================================================
   40. QUERY API
   ========================================================= */

async function submitQuery(
    query,
    options = {}
) {

    const payload = {

        query:
            String(
                query || ""
            ).trim(),

        ...(options || {})

    };


    if (
        !payload.query
    ) {

        throw new Error(
            "Please enter a question."
        );

    }


    return apiPost(
        API_CONFIG.ENDPOINTS.QUERY,
        payload
    );

}


/* =========================================================
   41. DOCUMENT API
   ========================================================= */

async function getDocuments(
    params = {}
) {

    return apiGet(
        API_CONFIG.ENDPOINTS.DOCUMENTS,
        params
    );

}


async function uploadDocument(
    file,
    metadata = {}
) {

    if (
        !file
    ) {

        throw new Error(
            "Please select a document."
        );

    }


    const formData =
        new FormData();


    formData.append(
        "file",
        file
    );


    Object.entries(
        metadata
    ).forEach(
        ([key, value]) => {

            if (
                value !== undefined &&
                value !== null
            ) {

                formData.append(
                    key,
                    value
                );

            }

        }
    );


    return apiUpload(
        API_CONFIG.ENDPOINTS.DOCUMENT_UPLOAD,
        formData,
        "POST"
    );

}


/* =========================================================
   42. AUDIT API
   ========================================================= */

async function getAuditLogs(
    params = {}
) {

    return apiGet(
        API_CONFIG.ENDPOINTS.AUDIT_LOG,
        params
    );

}


async function getAuditSummary(
    params = {}
) {

    return apiGet(
        API_CONFIG.ENDPOINTS.AUDIT_SUMMARY,
        params
    );

}


/* =========================================================
   43. TICKET API
   ========================================================= */

async function getTickets(
    params = {}
) {

    return apiGet(
        API_CONFIG.ENDPOINTS.TICKETS,
        params
    );

}


async function createTicket(
    payload
) {

    return apiPost(
        API_CONFIG.ENDPOINTS.TICKETS,
        payload
    );

}


async function updateTicket(
    ticketId,
    payload
) {

    return apiPut(
        `${API_CONFIG.ENDPOINTS.TICKETS}/${encodeURIComponent(
            ticketId
        )}`,
        payload
    );

}


/* =========================================================
   44. HEALTH CHECK
   ========================================================= */

async function checkApiHealth() {

    try {

        const response =
            await apiGet(
                API_CONFIG.ENDPOINTS.HEALTH
            );


        return {

            online:
                true,

            data:
                response

        };

    } catch (error) {

        return {

            online:
                false,

            error:
                error.message

        };

    }

}


/* =========================================================
   45. HEALTH STATUS UI
   ========================================================= */

async function updateHealthStatus(
    selector = "[data-api-status]"
) {

    const elements =
        document.querySelectorAll(
            selector
        );


    if (
        !elements.length
    ) {

        return;

    }


    const health =
        await checkApiHealth();


    elements.forEach(
        function (element) {

            if (
                health.online
            ) {

                element.textContent =
                    "API Online";

                element.dataset.status =
                    "online";

                element.style.color =
                    "#16a34a";

            } else {

                element.textContent =
                    "API Offline";

                element.dataset.status =
                    "offline";

                element.style.color =
                    "#dc2626";

            }

        }
    );

}


/* =========================================================
   46. FILE VALIDATION
   ========================================================= */

function validateDocumentFile(
    file,
    options = {}
) {

    if (
        !file
    ) {

        return {

            valid:
                false,

            message:
                "Please select a file."

        };

    }


    const allowedTypes =
        options.allowedTypes ||
        [
            "application/pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/msword",
            "text/plain"
        ];


    const maxSize =
        options.maxSize ||
        10 * 1024 * 1024;


    if (
        !allowedTypes.includes(
            file.type
        )
    ) {

        return {

            valid:
                false,

            message:
                "Unsupported document type. Use PDF, DOCX, DOC or TXT."

        };

    }


    if (
        file.size >
        maxSize
    ) {

        return {

            valid:
                false,

            message:
                `File size must be less than ${Math.round(
                    maxSize / 1024 / 1024
                )} MB.`

        };

    }


    return {

        valid:
            true,

        message:
            "File is valid."

    };

}


/* =========================================================
   47. FILE SIZE FORMAT
   ========================================================= */

function formatFileSize(
    bytes
) {

    const value =
        Number(
            bytes
        );


    if (
        !value
    ) {

        return "0 Bytes";

    }


    const units = [

        "Bytes",
        "KB",
        "MB",
        "GB"

    ];


    const index =
        Math.floor(
            Math.log(
                value
            ) /
            Math.log(
                1024
            )
        );


    return (
        (
            value /
            Math.pow(
                1024,
                index
            )
        ).toFixed(
            index === 0
                ? 0
                : 2
        ) +
        " " +
        units[index]
    );

}


/* =========================================================
   48. ERROR MESSAGE HELPER
   ========================================================= */

function getErrorMessage(
    error,
    fallback = "Something went wrong."
) {

    if (
        !error
    ) {

        return fallback;

    }


    if (
        typeof error ===
        "string"
    ) {

        return error;

    }


    return (
        error.message ||
        error.detail ||
        error.error ||
        fallback
    );

}


/* =========================================================
   49. SAFE JSON PARSE
   ========================================================= */

function safeJsonParse(
    value,
    fallback = null
) {

    if (
        typeof value !==
        "string"
    ) {

        return value;

    }


    try {

        return JSON.parse(
            value
        );

    } catch (error) {

        return fallback;

    }

}


/* =========================================================
   50. URL QUERY PARAMETER
   ========================================================= */

function getQueryParam(
    name
) {

    const params =
        new URLSearchParams(
            window.location.search
        );


    return params.get(
        name
    );

}


/* =========================================================
   51. COPY TO CLIPBOARD
   ========================================================= */

async function copyToClipboard(
    text
) {

    if (
        !navigator.clipboard
    ) {

        showToast(
            "Clipboard is not supported by this browser.",
            "error"
        );

        return false;

    }


    try {

        await navigator.clipboard.writeText(
            String(
                text || ""
            )
        );


        showToast(
            "Copied to clipboard.",
            "success"
        );


        return true;

    } catch (error) {

        showToast(
            "Unable to copy the text.",
            "error"
        );


        return false;

    }

}


/* =========================================================
   52. SCROLL TO TOP
   ========================================================= */

function scrollToTop() {

    window.scrollTo({

        top:
            0,

        behavior:
            "smooth"

    });

}


/* =========================================================
   53. LANDING PAGE
   ========================================================= */

function initializeLandingPage() {

    const navigation =
        document.querySelector(
            ".landing-nav"
        );


    if (
        !navigation
    ) {

        return;

    }


    function updateNavigation() {

        if (
            window.scrollY >
            30
        ) {

            navigation.classList.add(
                "scrolled"
            );

        } else {

            navigation.classList.remove(
                "scrolled"
            );

        }

    }


    updateNavigation();


    window.addEventListener(
        "scroll",
        updateNavigation,
        {
            passive:
                true
        }
    );


    document
        .querySelectorAll(
            'a[href^="#"]'
        )
        .forEach(
            function (link) {

                link.addEventListener(
                    "click",
                    function (event) {

                        const targetId =
                            this.getAttribute(
                                "href"
                            );


                        if (
                            !targetId ||
                            targetId === "#"
                        ) {

                            return;

                        }


                        const target =
                            document.querySelector(
                                targetId
                            );


                        if (
                            target
                        ) {

                            event.preventDefault();


                            target.scrollIntoView({

                                behavior:
                                    "smooth",

                                block:
                                    "start"

                            });

                        }

                    }
                );

            }
        );

}


/* =========================================================
   54. AUTH-AWARE LANDING BUTTON
   ========================================================= */

function initializeLandingAuthButton() {

    const authenticated =
        isAuthenticated();


    if (
        !authenticated
    ) {

        return;

    }


    document
        .querySelectorAll(
            'a[href*="login.html"]'
        )
        .forEach(
            function (link) {

                const text =
                    link.textContent
                        .trim()
                        .toLowerCase();


                if (
                    text.includes(
                        "sign in"
                    ) ||
                    text.includes(
                        "open workspace"
                    )
                ) {

                    link.textContent =
                        "Open Dashboard";


                    link.href =
                        getPagePath(
                            "dashboard.html"
                        );

                }

            }
        );

}


/* =========================================================
   55. GLOBAL LOGOUT HANDLER
   ========================================================= */

document.addEventListener(
    "click",
    function (event) {

        const logoutButton =
            event.target.closest(
                "[data-logout]"
            );


        if (
            logoutButton
        ) {

            event.preventDefault();


            const shouldLogout =
                window.confirm(
                    "Are you sure you want to sign out?"
                );


            if (
                shouldLogout
            ) {

                logoutUser();

            }

        }

    }
);


/* =========================================================
   56. GLOBAL MODAL HANDLER
   ========================================================= */

document.addEventListener(
    "click",
    function (event) {

        const closeButton =
            event.target.closest(
                "[data-modal-close]"
            );


        if (
            closeButton
        ) {

            event.preventDefault();


            const modalId =
                closeButton.dataset
                    .modalClose;


            if (
                modalId
            ) {

                closeModal(
                    `#${modalId}`
                );

            } else {

                const modal =
                    closeButton.closest(
                        ".modal"
                    );


                closeModal(
                    modal
                );

            }

        }

    }
);


/* =========================================================
   57. CLOSE MODAL ON OVERLAY CLICK
   ========================================================= */

document.addEventListener(
    "click",
    function (event) {

        if (
            event.target.classList.contains(
                "modal-overlay"
            )
        ) {

            const modal =
                event.target.closest(
                    ".modal"
                );


            closeModal(
                modal
            );

        }

    }
);


/* =========================================================
   58. ESC KEY
   ========================================================= */

document.addEventListener(
    "keydown",
    function (event) {

        if (
            event.key !==
            "Escape"
        ) {

            return;

        }


        document
            .querySelectorAll(
                ".modal:not(.hidden)"
            )
            .forEach(
                function (modal) {

                    closeModal(
                        modal
                    );

                }
            );

    }
);


/* =========================================================
   59. INITIALIZATION
   ========================================================= */

document.addEventListener(
    "DOMContentLoaded",
    function () {

        initializeMobileSidebar();

        initializeActiveNavigation();

        initializeUserUI();

        initializeLogoutButtons();

        initializePasswordToggles();

        initializeLandingPage();

        initializeLandingAuthButton();


        /*
         * Only check API health if the
         * page contains an API status element.
         */

        if (
            document.querySelector(
                "[data-api-status]"
            )
        ) {

            updateHealthStatus();

        }

    }
);


/* =========================================================
   60. GLOBAL API
   =========================================================
   
   Expose commonly used functions to other page scripts.
   ========================================================= */

window.EnterpriseAgent = {

    API_CONFIG,

    getApiUrl,

    apiRequest,

    apiGet,

    apiPost,

    apiPut,

    apiPatch,

    apiDelete,

    apiUpload,

    getAccessToken,

    setAccessToken,

    removeAccessToken,

    isAuthenticated,

    getCurrentUser,

    setCurrentUser,

    getCurrentRole,

    loginUser,

    logoutUser,

    fetchCurrentUser,

    requireAuthentication,

    requireRole,

    hasRole,

    navigateTo,

    getPagePath,

    escapeHtml,

    formatDate,

    formatNumber,

    formatCurrency,

    formatPercentage,

    formatLatency,

    formatFileSize,

    debounce,

    setButtonLoading,

    createSpinner,

    showToast,

    confirmAction,

    showElement,

    hideElement,

    openModal,

    closeModal,

    submitQuery,

    getDocuments,

    uploadDocument,

    getAuditLogs,

    getAuditSummary,

    getTickets,

    createTicket,

    updateTicket,

    checkApiHealth,

    updateHealthStatus,

    validateDocumentFile,

    getErrorMessage,

    safeJsonParse,

    getQueryParam,

    copyToClipboard,

    scrollToTop

};


/* =========================================================
   61. DYNAMIC SPINNER ANIMATION
   ========================================================= */

(function addSpinnerStyle() {

    if (
        document.getElementById(
            "enterprise-spinner-style"
        )
    ) {

        return;

    }


    const style =
        document.createElement(
            "style"
        );


    style.id =
        "enterprise-spinner-style";


    style.textContent = `

        @keyframes enterpriseSpin {

            from {
                transform: rotate(0deg);
            }

            to {
                transform: rotate(360deg);
            }

        }

        .button-spinner {

            width: 14px;

            height: 14px;

            border: 2px solid
                rgba(255,255,255,0.35);

            border-top-color:
                #ffffff;

            border-radius: 50%;

            display: inline-block;

            animation:
                enterpriseSpin
                0.7s linear infinite;

        }

    `;


    document.head.appendChild(
        style
    );

})();