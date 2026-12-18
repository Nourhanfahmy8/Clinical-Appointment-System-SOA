<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="pageTitle" value="Create account"/>
<c:set var="hideNav" value="true"/>
<%@ include file="/WEB-INF/jspf/header.jspf" %>

<div class="auth-wrap">
    <section class="card auth-card">
        <span class="eyebrow">Get started</span>
        <h1>Create your account</h1>
        <p class="lede">A few details and you can book your first appointment. Your password is stored securely as a hash.</p>

        <c:if test="${not empty authError}">
            <div class="alert alert-error"><c:out value="${authError}"/></div>
        </c:if>

        <form class="form-grid" action="${pageContext.request.contextPath}/register" method="post">
            <div class="field">
                <label for="name">Full name</label>
                <input id="name" name="name" type="text" maxlength="100" autocomplete="name"
                       value="<c:out value='${name}'/>" placeholder="Your full name" required>
            </div>
            <div class="field">
                <label for="email">Email</label>
                <input id="email" name="email" type="email" maxlength="100" autocomplete="email"
                       value="<c:out value='${email}'/>" placeholder="you@example.com" required>
            </div>
            <div class="field">
                <label for="phone">Phone number</label>
                <input id="phone" name="phone" type="tel" inputmode="numeric" pattern="01[0-9]{9}"
                       maxlength="11" autocomplete="tel" value="<c:out value='${phone}'/>"
                       placeholder="01012345678" title="11 digits starting with 01" required>
            </div>
            <div class="field">
                <label for="password">Password <span class="notice">(at least 6 characters)</span></label>
                <input id="password" name="password" type="password" minlength="6"
                       autocomplete="new-password" placeholder="Choose a password" required>
            </div>
            <div class="field">
                <label for="insurance">Insurance plan</label>
                <select id="insurance" name="insurance_plan_code">
                    <option value="" ${empty insurancePlan ? 'selected' : ''}>No insurance</option>
                    <option value="BASIC" ${insurancePlan == 'BASIC' ? 'selected' : ''}>Basic</option>
                    <option value="GOLD" ${insurancePlan == 'GOLD' ? 'selected' : ''}>Gold</option>
                    <option value="STAFF" ${insurancePlan == 'STAFF' ? 'selected' : ''}>University staff</option>
                </select>
            </div>
            <button class="btn btn-primary btn-block" type="submit">Create account</button>
        </form>

        <p class="auth-footer">Already registered?
            <a href="${pageContext.request.contextPath}/login">Sign in</a>
        </p>
    </section>
</div>

<%@ include file="/WEB-INF/jspf/footer.jspf" %>
