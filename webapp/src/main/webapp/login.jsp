<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title><c:out value="${clinicName}"/> - Sign in</title>
    <style>
        body{font-family:Arial,sans-serif;background:#f4f7fb;margin:0;color:#18324b}
        header{background:#1d6fb8;color:#fff;padding:18px 32px}
        main{max-width:440px;margin:48px auto;padding:28px;background:#fff;border-radius:12px;box-shadow:0 2px 10px #17324b18}
        h1{margin-top:0}label{display:block;margin:16px 0 6px;font-weight:bold}
        input{box-sizing:border-box;width:100%;padding:11px;border:1px solid #bdcbd8;border-radius:6px;font-size:16px}
        button{margin-top:20px;width:100%;padding:12px;background:#1d6fb8;color:#fff;border:0;border-radius:6px;font-size:16px;cursor:pointer}
        .message{padding:11px;border-radius:6px;background:#e8f2fb;color:#174b78}.error{background:#fff0ef;color:#9b2c22}
        .muted{color:#5d7183}
    </style>
</head>
<body>
<header><strong><c:out value="${clinicName}"/></strong></header>
<main>
    <h1>Welcome back</h1>
    <p class="muted">Sign in to find a doctor and view available appointment times.</p>
    <c:if test="${not empty notice}"><p class="message"><c:out value="${notice}"/></p></c:if>
    <c:if test="${not empty authError}"><p class="message error"><c:out value="${authError}"/></p></c:if>
    <form action="${pageContext.request.contextPath}/login" method="post">
        <label for="email">Email</label>
        <input id="email" name="email" type="email" autocomplete="email" required>
        <label for="password">Password</label>
        <input id="password" name="password" type="password" autocomplete="current-password" required>
        <button type="submit">Sign in</button>
    </form>
    <p class="muted">New to MediBook? <a href="${pageContext.request.contextPath}/register">Create an account</a></p>
</main>
</body>
</html>
