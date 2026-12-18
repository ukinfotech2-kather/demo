document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('login-form');
    if (!form) {
        return;
    }

    const usernameInput = document.getElementById('id_username');
    const passwordInput = document.getElementById('id_password');
    const usernameError = document.getElementById('username-error');
    const passwordError = document.getElementById('password-error');
    const errorBanner = document.getElementById('form-error-banner');
    const submitButton = document.getElementById('login-submit');
    const togglePasswordButton = document.getElementById('toggle-password');

    const defaultButtonLabel = submitButton.textContent.trim();

    function clearBanner() {
        errorBanner.textContent = '';
        errorBanner.classList.add('is-hidden');
    }

    function showBanner(messages) {
        errorBanner.textContent = '';
        messages.forEach((msg) => {
            const p = document.createElement('p');
            p.textContent = msg;
            errorBanner.appendChild(p);
        });
        errorBanner.classList.remove('is-hidden');
    }

    function setFieldError(input, errorEl, message) {
        const group = input.closest('.form-group');
        errorEl.textContent = message || '';
        if (message) {
            group.classList.add('has-error');
            input.setAttribute('aria-invalid', 'true');
        } else {
            group.classList.remove('has-error');
            input.removeAttribute('aria-invalid');
        }
    }

    function validateUsername() {
        const value = usernameInput.value.trim();
        if (!value) {
            setFieldError(usernameInput, usernameError, 'Please enter your username.');
            return false;
        }
        if (value.length > 150) {
            setFieldError(
                usernameInput,
                usernameError,
                'Username must be 150 characters or fewer.'
            );
            return false;
        }
        setFieldError(usernameInput, usernameError, '');
        return true;
    }

    function validatePassword() {
        if (!passwordInput.value) {
            setFieldError(passwordInput, passwordError, 'Please enter your password.');
            return false;
        }
        setFieldError(passwordInput, passwordError, '');
        return true;
    }

    function setSubmitting(isSubmitting) {
        submitButton.disabled = isSubmitting;
        submitButton.textContent = isSubmitting ? 'Signing in...' : defaultButtonLabel;
    }

    if (togglePasswordButton) {
        togglePasswordButton.addEventListener('click', () => {
            const showing = passwordInput.type === 'text';
            passwordInput.type = showing ? 'password' : 'text';
            togglePasswordButton.textContent = showing ? 'Show' : 'Hide';
            togglePasswordButton.setAttribute('aria-pressed', String(!showing));
            togglePasswordButton.setAttribute(
                'aria-label',
                showing ? 'Show password' : 'Hide password'
            );
        });
    }

    usernameInput.addEventListener('input', () => {
        if (usernameError.textContent) {
            validateUsername();
        }
        clearBanner();
    });

    passwordInput.addEventListener('input', () => {
        if (passwordError.textContent) {
            validatePassword();
        }
        clearBanner();
    });

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        clearBanner();

        const isUsernameValid = validateUsername();
        const isPasswordValid = validatePassword();

        if (!isUsernameValid) {
            usernameInput.focus();
            return;
        }
        if (!isPasswordValid) {
            passwordInput.focus();
            return;
        }

        // Normalize surrounding whitespace on username before submission.
        usernameInput.value = usernameInput.value.trim();
        setSubmitting(true);

        try {
            const response = await fetch(form.action, {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    Accept: 'application/json',
                },
                body: new FormData(form),
                credentials: 'same-origin',
            });

            const contentType = response.headers.get('content-type') || '';
            if (!contentType.includes('application/json')) {
                showBanner([
                    'Unable to complete sign-in. Please refresh the page and try again.',
                ]);
                return;
            }

            const data = await response.json();
            if (response.ok && data.ok) {
                window.location.assign(data.redirect_url || '/');
                return;
            }

            const errors = data.errors || {};
            const fields = errors.fields || {};

            if (fields.username && fields.username.length > 0) {
                setFieldError(usernameInput, usernameError, fields.username[0]);
            }
            if (fields.password && fields.password.length > 0) {
                setFieldError(passwordInput, passwordError, fields.password[0]);
            }

            const nonFieldErrors = errors.non_field_errors || [];
            if (nonFieldErrors.length > 0) {
                showBanner(nonFieldErrors);
                passwordInput.value = '';
                passwordInput.focus();
            } else if (!fields.username && !fields.password) {
                showBanner(['Invalid login attempt. Please check your credentials.']);
            }
        } catch (_error) {
            showBanner([
                'Network error while signing in. Check your connection and try again.',
            ]);
        } finally {
            setSubmitting(false);
        }
    });
});
