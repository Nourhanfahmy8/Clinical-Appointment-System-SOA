<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<fmt:setLocale value="en_US"/>
<c:if test="${empty pageReady}"><c:redirect url="${empty sessionScope.patient_id ? '/login' : '/doctors'}"/></c:if>
<c:set var="pageTitle" value="Find a doctor"/>
<c:set var="activePage" value="doctors"/>
<%@ include file="/WEB-INF/jspf/header.jspf" %>

<div class="page-head">
    <div>
        <span class="eyebrow">Step 1 of 3</span>
        <h1>Find the right doctor</h1>
        <p class="lede">Choose a specialty, compare consultation fees, and pick a time that works for you.</p>
    </div>
    <a class="btn btn-ghost" href="${pageContext.request.contextPath}/my-appointments">My appointments</a>
</div>

<div class="card">
    <form class="filters" action="${pageContext.request.contextPath}/doctors" method="get">
        <div class="field">
            <label for="specialty">Specialty</label>
            <select name="specialty" id="specialty">
                <option value="">All specialties</option>
                <c:forEach var="sp" items="${specialties}">
                    <option value="${sp}" ${sp == selectedSpecialty ? 'selected' : ''}>
                        <c:out value="${sp}"/>
                    </option>
                </c:forEach>
            </select>
        </div>
        <button class="btn btn-primary" type="submit">Show doctors</button>
        <c:if test="${not empty selectedSpecialty}">
            <a class="btn btn-ghost" href="${pageContext.request.contextPath}/doctors">Clear filter</a>
        </c:if>
    </form>
</div>

<c:choose>
    <c:when test="${empty doctors}">
        <div class="empty-state">
            <h2>No doctors found</h2>
            <p>Try another specialty, or clear the filter to see everyone.</p>
            <a class="btn btn-secondary" href="${pageContext.request.contextPath}/doctors">Show all doctors</a>
        </div>
    </c:when>
    <c:otherwise>
        <div class="grid doctor-grid">
            <c:forEach var="d" items="${doctors}">
                <article class="card doctor-card">
                    <div>
                        <span class="tag"><c:out value="${d.specialty}"/></span>
                        <h3><c:out value="${d.name}"/></h3>
                    </div>
                    <div class="doctor-meta">
                        <span>Room <strong><c:out value="${d.room}"/></strong></span>
                        <span>Consultation <strong><fmt:formatNumber value="${d.consultationFee}"
                                minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</strong></span>
                    </div>
                    <div class="actions">
                        <a class="btn btn-primary" href="${pageContext.request.contextPath}/slots?doctor_id=${d.doctorId}">
                            View available times
                        </a>
                    </div>
                </article>
            </c:forEach>
        </div>
    </c:otherwise>
</c:choose>

<%@ include file="/WEB-INF/jspf/footer.jspf" %>
