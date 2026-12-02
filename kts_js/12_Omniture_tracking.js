s.pageName = omn['pageName'];
s.channel = omn['channel'];
s.server = omn['server'];
s.prop30 = s.pageName;
s.t();

globalSearchTracking = function () {
    try {
        // This is for Search Type
        if (omn !== undefined && omn.search !== undefined && omn.search.searchType !== undefined && omn.search.searchType == "Global Search") {

            //This is for keyword used in Search Type
            var keyword = omn.search.searchCriteria.keyword;
            if (keyword == "") {
                keyword = "Keyword";
            };
            s.prop1 = keyword;

            if (omn.search.searchCriteria !== undefined) {
                // This is for Industry used in Global Search Type
                if (omn.search.searchCriteria.industries !== undefined && omn.search.searchCriteria.industries != null && omn.search.searchCriteria.industries.length > 0) {
                    s.prop17 = omn.search.searchCriteria.industries.join(",");
                }
                // This is for services used in Global Search Type
                if (omn.search.searchCriteria.services !== undefined && omn.search.searchCriteria.services != null && omn.search.searchCriteria.services.length > 0) {
                    s.prop18 = omn.search.searchCriteria.services.join(",");
                }
                // This is for Insights used in Global Search Type
                if (omn.search.searchCriteria.insights !== undefined && omn.search.searchCriteria.insights != null && omn.search.searchCriteria.insights.length > 0) {
                    s.prop19 = omn.search.searchCriteria.insights.join(",");
                }
                // This is for offices used in Global Search Type
                if (omn.search.searchCriteria.offices !== undefined && omn.search.searchCriteria.offices != null && omn.search.searchCriteria.offices.length > 0) {
                    s.prop20 = omn.search.searchCriteria.offices.join(",");
                }

                s.prop30 = s.pageName;
                s.linkTrackVars = 'prop1,prop17,prop18,prop19,prop20,prop30';
                s.tl(this, 'o', 'Global Search');
                s.prop1 = s.prop17 = s.prop18 = s.prop19 = s.prop20 = s.prop30 = (function () { return; })();
            }
        }
    }catch(t){}
}
insightsSearchTracking = function () {
    try {
        var doesSearchCriteriaExist = "false";
        //debugger;
        // This is for Search Type
        if (omn !== undefined && omn.search !== undefined && omn.search.searchType !== undefined && omn.search.searchType == "Insights") {

            //This is for keyword used in Search Type
            var keyword = omn.search.searchCriteria.keyword;
            if (keyword != null && keyword != "") {
                doesSearchCriteriaExist = "true";
                s.prop7 = keyword;
            }

            if (omn.search.searchCriteria !== undefined) {
                // This is for Industry used in insights Search Type
                if (omn.search.searchCriteria.industries !== undefined && omn.search.searchCriteria.industries != null && omn.search.searchCriteria.industries.length > 0) {
                    s.prop8 = omn.search.searchCriteria.industries.join(",");
                    doesSearchCriteriaExist = "true";
                }

                // This is for services used in insights Search Type
                if (omn.search.searchCriteria.services !== undefined && omn.search.searchCriteria.services != null && omn.search.searchCriteria.services.length > 0) {
                    s.prop9 = omn.search.searchCriteria.services.join(",");
                    doesSearchCriteriaExist = "true";
                }
                // This is for offices used in insights Search Type
                if (omn.search.searchCriteria.offices !== undefined && omn.search.searchCriteria.offices != null && omn.search.searchCriteria.offices.length > 0) {
                    s.prop21 = omn.search.searchCriteria.offices.join(",");
                    doesSearchCriteriaExist = "true";
                }
                // This is for Type used in insights Search Type
                if (omn.search.searchCriteria.insightsType !== undefined && omn.search.searchCriteria.insightsType != null && omn.search.searchCriteria.insightsType.length > 0) {
                    s.prop12 = omn.search.searchCriteria.insightsType.join(",");
                    doesSearchCriteriaExist = "true";
                }
                // This is for blogs used in blog Search Type
                if (omn.search.searchCriteria.blogs !== undefined && omn.search.searchCriteria.blogs != null && omn.search.searchCriteria.blogs.length > 0) {
                    s.prop35 = omn.search.searchCriteria.blogs.join(",");
                    doesSearchCriteriaExist = "true";
                }
            }

            if (doesSearchCriteriaExist == "true") {
                s.prop30 = s.pageName;
                s.linkTrackVars = 'prop7,prop8,prop9,prop21,prop12,prop30,prop35';
                s.tl(this, 'o', 'Insights');
                s.prop7 = s.prop8 = s.prop9 = s.prop21 = s.prop12 = s.prop35 = s.prop30 = (function () { return; })();
            }

        }
    } catch(t) {}
}

peoplesearchTracking = function () {
    try {
        var doesSearchCriteriaExist = "false";

        // This is for Search Type
        if (omn !== undefined && omn.search !== undefined && omn.search.searchType !== undefined && omn.search.searchType == "People") {

            //This is for keyword used in Search Type
            var keyword = omn.search.searchCriteria.keyword;
            if (keyword != null && keyword != "") {
                s.prop25 = keyword;
                doesSearchCriteriaExist = "true";
            }

            if (omn.search.searchCriteria !== undefined) {
                // This is for Industry used in Bio Search Type
                if (omn.search.searchCriteria.industries !== undefined && omn.search.searchCriteria.industries != null && omn.search.searchCriteria.industries.length > 0) {
                    s.prop27 = omn.search.searchCriteria.industries.join(",");
                    doesSearchCriteriaExist = "true";
                }

                // This is for services used in Bio Search Type
                if (omn.search.searchCriteria.services !== undefined && omn.search.searchCriteria.services != null && omn.search.searchCriteria.services.length > 0) {
                    s.prop26 = omn.search.searchCriteria.services.join(",");
                    doesSearchCriteriaExist = "true";
                }
                // This is for offices used in Bio Search Type
                if (omn.search.searchCriteria.offices !== undefined && omn.search.searchCriteria.offices != null && omn.search.searchCriteria.offices.length > 0) {
                    s.prop28 = omn.search.searchCriteria.offices.join(",");
                    doesSearchCriteriaExist = "true";
                }
                // This is for Title used in Bio Search Type
                if (omn.search.searchCriteria.bioTitle !== undefined && omn.search.searchCriteria.bioTitle != null && omn.search.searchCriteria.bioTitle.length > 0) {
                    s.prop29 = omn.search.searchCriteria.bioTitle.join(",");
                    doesSearchCriteriaExist = "true";
                }
            }

            if (doesSearchCriteriaExist == "true") {
                s.prop30 = s.pageName;
                s.linkTrackVars = 'prop25,prop27,prop26,prop28,prop29,prop30';
                s.tl(this, 'o', 'People');
                s.prop25 = s.prop27 = s.prop26 = s.prop28 = s.prop29 = s.prop30 = (function () { return; })();
            }


        }
    } catch(t) {}
}

vcardDownload = function () {
    try {
        s.prop23 = s.eVar3 = omn.dataOmnitureClick;
        s.events = 'event7';
        s.prop30 = s.pageName;
        s.linkTrackVars = 'prop23,eVar3,events,prop30';
        s.linkTrackEvents = 'event7';
        s.tl(this, 'o', 'Vcard download');
        s.prop23 = s.eVar3 = s.events = s.prop30 = (function () { return; })();
    } catch(t) {}
}

emailClick = function () {
    try {
        s.prop22 = s.eVar4 = omn.dataOmnitureClick;
        s.events = 'event8';
        s.prop30 = s.pageName;
        s.linkTrackVars = 'prop22,eVar4,events,prop30';
        s.linkTrackEvents = 'event8';
        s.tl(this, 'o', 'Email Click');
        s.prop22 = s.eVar4 = s.events = s.prop30 = (function () { return; })();
    } catch (t) { }
}

pdfDownload = function () {
    try {
        s.prop24 = s.eVar6 = omn.dataOmnitureClick;
        s.events = 'event10';
        s.prop30 = s.pageName;
        s.prop31 = $(this).attr("href");
        s.linkTrackVars = 'prop24,eVar6,events,prop30';
        s.linkTrackEvents = 'event10';
        s.tl(this, 'o', 'Pdf download');
        s.prop24 = s.eVar6 = s.events = s.prop30 = s.prop31 = (function () { return; })();
    } catch(t) {}
}
// Social Media Sharing

socialSharing = function () {
    try {
        s.prop32 = s.eVar7 = omn.Class;
        s.prop30 = s.pageName;
        s.linkTrackVars = 'prop32,eVar7,prop30';
        s.tl(this, 'o', 'Social Sharing');
        s.prop32 = s.eVar7 = s.prop30 = (function () { return; })();
    } catch (t) { }
}

// Contact Us form Submission

$(document).ready(function () {
    try {
        var $wffmForm = $('[data-wffm]');
        $wffmForm.on('submit', onSubmit);

        function onSubmit(e) {
            e.preventDefault();
            setTimeout(function () {
                var summary = $('.validation-summary-errors li').text();
                if (summary == "") {
                    s.prop30 = s.pageName;
                    s.events = 'event1';
                    s.linkTrackVars = 'events';
                    s.linkTrackEvents = 'event1';
                    s.tl(this, 'o', 'Contact Form Submission');
                    s.events = s.prop30 = (function () { return; })();
                }

            }, 1);
        }
    }catch(t) {}
});

// Event Registration And White paper Download form Submission
function ValidEmailAddress(emailAddress) {
    var expr = new RegExp(/^(("[\w-\s]+")|([\w-]+(?:\.[\w-]+)*)|("[\w-\s]+")([\w-]+(?:\.[\w-]+)*))(@((?:[\w-]+\.)*\w[\w-]{0,66})\.([a-z]{2,6}(?:\.[a-z]{2})?)$)|(@\[?((25[0-5]\.|2[0-4][0-9]\.|1[0-9]{2}\.|[0-9]{1,2}\.))((25[0-5]|2[0-4][0-9]|1[0-9]{2}|[0-9]{1,2})\.){2}(25[0-5]|2[0-4][0-9]|1[0-9]{2}|[0-9]{1,2})\]?$)/i);
    return expr.test(emailAddress);
};


$("#btnGatedContent").click(function () {
    try {
        var fname = $("#txtFName").val();
        var lname = $("#txtLName").val();
        var cname = $("#txtCName").val();
        var email = $("#txtEmail").val();
        if (fname.trim() == "" || lname.trim() == "" || cname.trim() == "" || email == "") {
            return false;
        }
        if (!ValidEmailAddress(email)) {
            return false;
        }
        s.prop33 = s.pageName;
        if (s.pageName.indexOf("Insights_Events") != -1) {
            s.events = 'event3';
            s.linkTrackVars = 'events';
            s.linkTrackEvents = 'event3';
        }
        if (s.pageName.indexOf("Insights_News") != -1) {
            s.events = 'event11';
            s.linkTrackVars = 'events';
            s.linkTrackEvents = 'event11';
        }
        s.linkTrackVars = "prop33";
        s.tl(this, 'o', 'Registration Form Submission');
        s.events = s.prop33 = (function () { return; })();
    } catch(t) {

    }
})
