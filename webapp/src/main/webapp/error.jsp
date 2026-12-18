<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:if test="${empty errorMessage}">
    <c:redirect url="${empty sessionScope.patient_id ? '/login' : '/doctors'}"/>
</c:if>
<c:set var="pageTitle" value="Something went wrong"/>
<%@ include file="/WEB-INF/jspf/header.jspf" %>

<div class="error-wrap">
    <section class="card">
        <span class="eyebrow">Please try again</span>
        <h1>We could not complete that request</h1>
        <p class="lede">The service explained what happened:</p>
        <div class="alert alert-error" role="alert"><c:out value="${errorMessage}"/></div>
        <div class="actions">
            <a class="btn btn-primary" href="${pageContext.request.contextPath}/doctors">Back to doctors</a>
            <c:if test="${not empty sessionScope.patient_id}">
                <a class="btn btn-secondary" href="${pageContext.request.contextPath}/my-appointments">My appointments</a>
                <a class="btn btn-ghost" href="${pageContext.request.contextPath}/doctor">Doctor dashboard</a>
            </c:if>
            <c:if test="${empty sessionScope.patient_id}">
                <a class="btn btn-ghost" href="${pageContext.request.contextPath}/login">Sign in</a>
            </c:if>
        </div>
    </section>
</div>

<%@ include file="/WEB-INF/jspf/footer.jspf" %>
