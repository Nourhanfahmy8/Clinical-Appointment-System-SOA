<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="pageTitle" value="Sign in"/>
<c:set var="hideNav" value="true"/>
<%@ include file="/WEB-INF/jspf/header.jspf" %>

<div class="auth-wrap">
    <section class="card auth-card">
        <span class="eyebrow">Welcome back</span>
        <h1>Sign in</h1>
        <p class="lede">Use your email and password to see available doctors and manage your appointments.</p>

        <c:if test="${not empty notice}">
            <div class="alert alert-success"><c:out value="${notice}"/></div>
        </c:if>
        <c:if test="${not empty authError}">
            <div class="alert alert-error"><c:out value="${authError}"/></div>
        </c:if>

        <form class="form-grid" action="${pageContext.request.contextPath}/login" method="post">
            <div class="field">
                <label for="email">Email</label>
                <input id="email" name="email" type="email" autocomplete="email"
                       placeholder="you@example.com" required>
            </div>
            <div class="field">
                <label for="password">Password</label>
                <input id="password" name="password" type="password"
                       autocomplete="current-password" placeholder="Your password" required>
            </div>
            <button class="btn btn-primary btn-block" type="submit">Sign in</button>
        </form>

        <p class="auth-footer">New to <c:out value="${clinicName}"/>?
            <a href="${pageContext.request.contextPath}/register">Create an account</a>
        </p>
    </section>
</div>

<%@ include file="/WEB-INF/jspf/footer.jspf" %>
