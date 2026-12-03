<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title><c:out value="${clinicName}"/> - Create account</title>
    <style>
        body{font-family:Arial,sans-serif;background:#f4f7fb;margin:0;color:#18324b}
        header{background:#1d6fb8;color:#fff;padding:18px 32px}
        main{max-width:480px;margin:32px auto;padding:28px;background:#fff;border-radius:12px;box-shadow:0 2px 10px #17324b18}
        h1{margin-top:0}label{display:block;margin:14px 0 6px;font-weight:bold}
        input,select{box-sizing:border-box;width:100%;padding:10px;border:1px solid #bdcbd8;border-radius:6px;font-size:16px}
        button{margin-top:20px;width:100%;padding:12px;background:#1d6fb8;color:#fff;border:0;border-radius:6px;font-size:16px;cursor:pointer}
        .message{padding:11px;border-radius:6px;background:#fff0ef;color:#9b2c22}.muted{color:#5d7183}
    </style>
</head>
<body>
<header><strong><c:out value="${clinicName}"/></strong></header>
<main>
    <h1>Create your account</h1>
    <p class="muted">Your password is securely hashed by the Patient service.</p>
    <c:if test="${not empty authError}"><p class="message"><c:out value="${authError}"/></p></c:if>
    <form action="${pageContext.request.contextPath}/register" method="post">
        <label for="name">Full name</label>
        <input id="name" name="name" type="text" maxlength="100" autocomplete="name" value="<c:out value='${name}'/>" required>
        <label for="email">Email</label>
        <input id="email" name="email" type="email" maxlength="100" autocomplete="email" value="<c:out value='${email}'/>" required>
        <label for="phone">Phone number</label>
        <input id="phone" name="phone" type="tel" inputmode="numeric" pattern="01[0-9]{9}" maxlength="11" autocomplete="tel" value="<c:out value='${phone}'/>" placeholder="01012345678" required>
        <label for="password">Password (at least 6 characters)</label>
        <input id="password" name="password" type="password" minlength="6" autocomplete="new-password" required>
        <label for="insurance">Insurance plan</label>
        <select id="insurance" name="insurance_plan_code">
            <option value="" ${empty insurancePlan ? 'selected' : ''}>No insurance</option>
            <option value="BASIC" ${insurancePlan == 'BASIC' ? 'selected' : ''}>Basic</option>
            <option value="GOLD" ${insurancePlan == 'GOLD' ? 'selected' : ''}>Gold</option>
            <option value="STAFF" ${insurancePlan == 'STAFF' ? 'selected' : ''}>University staff</option>
        </select>
        <button type="submit">Create account</button>
    </form>
    <p class="muted">Already registered? <a href="${pageContext.request.contextPath}/login">Sign in</a></p>
</main>
</body>
</html>
