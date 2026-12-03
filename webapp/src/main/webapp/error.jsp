<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title><c:out value="${clinicName}"/> - Service message</title>
    <style>
        body{font-family:Arial,sans-serif;background:#f4f7fb;margin:0;color:#18324b}
        header{background:#1d6fb8;color:#fff;padding:18px 32px}
        main{max-width:620px;margin:48px auto;padding:28px;background:#fff;border-radius:12px}
        .message{padding:14px;background:#fff0ef;border-radius:6px;color:#8d2a22}
        a{color:#1d6fb8}
    </style>
</head>
<body>
<header><strong><c:out value="${clinicName}"/></strong></header>
<main>
    <h1>We could not complete that request</h1>
    <p class="message"><c:out value="${errorMessage}"/></p>
    <p><a href="${pageContext.request.contextPath}/doctors">Back to doctors</a> ·
       <a href="${pageContext.request.contextPath}/login">Sign in</a></p>
</main>
</body>
</html>
