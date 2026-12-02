var _debug = false;

if (_debug) console.log("utility.js loaded");

function isTouchDevice() {
    "use strict";
    try {
        document.createEvent("TouchEvent");
        jQuery('html, body').css({ 'overflow': 'auto', '-webkit-overflow-scrolling': 'auto' });
        return true;
    } catch (e) {
        jQuery('html,body').css({ 'overflow': 'none', '-webkit-overflow-scrolling': 'none' });
        return false;
    }
}


var vpWidth, vpHeight, menutop, menuactivetop, searchtop, headertopmargin, containerWidth, leftPosition, tallest, thisHeight, restHeight, flyoutBtnheight, flyoutContainerheight, bodymarginTop, menutopscrolled, totalWidth, leftMargin, whitePaperHref, iconsClick;


/*viewport height calculation*/
function viewport() {
    var e = window;
    // ReSharper disable once DuplicatingLocalDeclaration
    var a = 'inner';
    if (!('innerWidth' in window)) {
        a = 'client';
        e = document.documentElement || document.body;
    }
    return { width: e[a + 'Width'], height: e[a + 'Height'] };
    if (_debug) console.log("view port width & height calcualtion");
}
/*viewport height calculation*/

jQuery(function () {
    "use strict";

    vpWidth = viewport().width;
    vpHeight = viewport().height;

    jQuery(".explorebtn").click(function () {
        jQuery('html, body').animate({ scrollTop: jQuery(".body-container").offset().top - jQuery("header").height() }, 750);
    })

    // text opacity and matrix transformation change with scroll
    var fadeStart = 0 //  scroll or less will equiv to 1 opacity
    , fadeUntil = vpHeight / 3
    // scroll or more will equiv to 0 opacity
    //, herobannerimage = jQuery('.herobanner .carousel-inner .item .bgheroimg')
    , herobannertext = jQuery('.herobanner .carousel-inner .item .container')
    , herobannerindicators = jQuery('.herobanner .carousel-indicators')
    , heroarrow = jQuery('.herobanner .carousel-control')
    , arrow = jQuery(".explorebtn");

    function parallax() {
        var offset = jQuery(window).scrollTop(), opacity = 0, texttransformation = offset / 2;
        //transformation=-offset/2;
        //transformation=-offset/2, 
        //for opacity
        if (offset <= fadeStart) {
            opacity = 1;
        } else if (offset <= fadeUntil) {
            opacity = 1 - offset / fadeUntil;
        }
        //herobannertext.css('opacity', opacity);
        //for opacity

        //for matrix transformation
        //herobannerimage.css({'opacity': opacity,'transform':"matrix(1, 0, 0, 1, 0,"+transformation+")"});
        heroarrow.css({ 'opacity': opacity, 'transform': "matrix(1, 0, 0, 1, 0," + texttransformation + ")" });
        herobannerindicators.css({ 'opacity': opacity, 'transform': "matrix(1, 0, 0, 1, 0," + texttransformation + ")" });
        herobannertext.css({ 'opacity': opacity, 'transform': "matrix(1, 0, 0, 1, 0," + texttransformation + ")" });
        arrow.css({ 'opacity': opacity, 'transform': "matrix(1, 0, 0, 1, 0," + texttransformation + ")" });
        //for matrix transformation
    }

    jQuery('body').on({
        'touchmove': function () {
            //console.log(jQuery(this).scrollTop()); // Replace this with your code.
            if (vpWidth >= 768) { parallax(); }
        }
    });

    jQuery(window).scroll(function () {
        if (vpWidth >= 768) { parallax(); }
    });
    // text opacity and matrix transformation change with scroll


    /*fly out height & width generation*/

    function flyoutHeight() {
        //debugger;
        //console.log(jQuery(".CoveoSearchInterface").size() + "working3");
        jQuery(".floatingmenu, .flyout-conatiner").removeAttr("style");
        jQuery(".floatingmenu").css("opacity", 1);
        if (vpWidth < 768) {
            flyoutBtnheight = jQuery(".ideacenter").height();
            restHeight = jQuery("header").height() + jQuery(".ideacenter").height();
            flyoutContainerheight = vpHeight - restHeight;
            if (jQuery(".floatingmenu").hasClass("open")) {
                jQuery(".floatingmenu").height(vpHeight - jQuery("header").height());
            } else {
                jQuery(".floatingmenu").height(flyoutBtnheight);
            }
            jQuery(".flyout-conatiner").css({ "height": flyoutContainerheight, "overflow-y": "auto" });
            if (_debug) console.log("fly out height in mobile");
        } else {
            totalWidth = jQuery(".flyout-conatiner").outerWidth(true) + jQuery(".ideacenter").width();
            leftMargin = (totalWidth + 7) - jQuery(".ideacenter").width();
            //debugger;
            jQuery(".flyout-conatiner").css({ "width": jQuery(".flyout-conatiner").outerWidth(true) });
            jQuery(".floatingmenu").css({ "left": -leftMargin });
            if (_debug) console.log("fly out height in above mobile");
        }
    }


    if (jQuery(".flyoutInsight").size() == 0) {
        flyoutHeight();
    }

    /*fly out height & width generation*/


    /*flyout resize only starts*/
    function flyoutmenuresize() {
        //debugger;
        totalWidth = jQuery(".flyout-conatiner").outerWidth(true) + jQuery(".ideacenter").width();
        leftMargin = (totalWidth + 7) - jQuery(".ideacenter").width();

        if (jQuery(".floatingmenu").hasClass("open")) {
            jQuery(".floatingmenu, .flyout-conatiner").removeAttr("style");

        } else {
            jQuery(".floatingmenu").css({ "left": -leftMargin });

        }
        jQuery(".flyout-conatiner").css({ "width": jQuery(".flyout-conatiner").outerWidth(true) });

        if (_debug) console.log("fly out width calculation in above 767");
    }
    /*flyout resize only ends*/


    /*flyout starts*/
    var flyoutStatus = false;
    jQuery('.ideacenter').click(function () {
        //jQuery(".floatingmenu").removeAttr("style");
        //debugger;
        totalWidth = jQuery(".flyout-conatiner").outerWidth(true) + jQuery(".ideacenter").width();
        leftMargin = (totalWidth + 7) - jQuery(".ideacenter").width();
        if (flyoutStatus == false) {


            if (vpWidth < 768) {
                jQuery("body").addClass("fixed");
                jQuery(".floatingmenu").css({ "height": (vpHeight - jQuery("header").height()) });
            } else {
                jQuery(this).addClass('active');
                jQuery(".floatingmenu").animate({ left: 0 }, 350);
            }

            jQuery(this).parent().addClass("open").find(".fa").removeClass("fa-chevron-right").addClass("fa-times");

            flyoutStatus = true;
            if (_debug) console.log("ideacenter opened");
        }
        else {
            if (vpWidth < 768) {
                jQuery(".floatingmenu").css({ "height": jQuery(".ideacenter").height() });
            } else {
                jQuery(this).removeClass('active');
                jQuery(".floatingmenu").animate({ left: "-" + (leftMargin) }, 350);
            }

            jQuery("body").removeClass("fixed");
            jQuery(this).parent().removeClass("open").find(".fa").addClass("fa-chevron-right").removeClass("fa-times");
            flyoutStatus = false;
            //}
            if (_debug) console.log("ideacenter closed");
        }
    });


    jQuery(document).keyup(function (e) {
        if (e.which == 27 && flyoutStatus == true) {
            totalWidth = jQuery(".flyout-conatiner").outerWidth(true) + jQuery(".ideacenter").width();
            leftMargin = (totalWidth + 7) - jQuery(".ideacenter").width();
            //if ((".ideacenter").hasClass("active")) {
            jQuery(".ideacenter").removeClass('active');
            jQuery("body").removeClass("fixed");
            jQuery(".ideacenter").parent().removeClass("open").find(".fa").addClass("fa-chevron-right").removeClass("fa-times");
            jQuery(".floatingmenu").animate({ left: "-" + (leftMargin) }, 350);
            flyoutStatus = false;
            if (_debug) console.log("ideacenter closed in pressing escape button");
            // }

        }   // esc
    });
    /*flyout ends*/


    /*services or industries landing page: the listing is the only one in the row, so it is
      laid out full width in two columns (see main.css). Its top level is a heading for the
      list indented beneath it rather than something to open and close, so those items get
      no toggle and no icon - every level below them keeps theirs.*/
    var standaloneListing = jQuery(".serviceList > .listing.treeListing:only-child");
    var staticTopLevel = standaloneListing.find("ul.first-level-item > li");

    /*service list*/
    jQuery(".serviceList ul > li").not(staticTopLevel).each(function () {
        //debugger;
        if (jQuery(this).find("ul").length > 0) {
            jQuery(this).find(">span").append("<i class='fa fa-plus-circle' aria-hidden='true'></i>");

        }
    });

    /*the level below a static top-level item is always on show (see main.css), and the
      styling for it hangs off the active class the expand/collapse handlers would
      otherwise be maintaining.*/
    staticTopLevel.filter(function () {
        return jQuery(this).children("ul.second-level-item").length > 0;
    }).addClass("active");

    /*with the top level fixed open, the "Expand All" toggle is only there for the levels
      below it - nothing to open if the tree stops at the second level.*/
    if (standaloneListing.length > 0 && standaloneListing.find("ul.third-level-item").length === 0) {
        standaloneListing.find(".expandallBtn").hide();
    }

    if (_debug && standaloneListing.length > 0) console.log("standalone listing top level fixed open");


    var parentDivs = jQuery(".first-level-item > li > span").siblings(".second-level-item"), childDivs = jQuery(".secondlevel").siblings(".third-level-item");

    jQuery(".firstlevel > .fa").click(function () {
        //debugger;
        
            if (jQuery(".expandallBtn").hasClass("clicked")) {

            } else {
                parentDivs.slideUp();
            }
            
            if (jQuery(this).parent().next().is(':hidden')) {
                jQuery(".first-level-item > li > span").find(".fa").removeClass("fa-minus-circle");
                jQuery(".first-level-item > li").removeClass("active");
                jQuery(this).addClass("fa-minus-circle");
                jQuery(this).parent().parent().addClass("active");
                jQuery(this).parent().next().slideDown();
            } else {
                jQuery(this).removeClass("fa-minus-circle");
                jQuery(this).parent().parent().removeClass("active");
                jQuery(this).parent().next().slideUp();
            }
       

    });

    jQuery(".secondlevel > .fa").click(function () {

        var icon = jQuery(this);
        var branch = icon.parent().parent();    /*the li that holds the nested level*/
        var nested = icon.parent().next();

        /*one branch open at a time, unless the tree is already on show - either because
          "Expand All" is on, or because this is the services or industries landing page,
          where the top level does not collapse and branches stand open alongside it.*/
        if (!jQuery(".expandallBtn").hasClass("clicked") && !branch.closest(".listing").is(standaloneListing)) {
            childDivs.slideUp();
            jQuery(".secondlevel").find(".fa").removeClass("fa-minus-circle");
            jQuery(".secondlevel").parent().removeClass("active");
        }

        if (nested.is(':hidden')) {
            icon.addClass("fa-minus-circle");
            branch.addClass("active");
            nested.slideDown();
        } else {
            icon.removeClass("fa-minus-circle");
            branch.removeClass("active");
            nested.slideUp();
        }

    });


    jQuery(".expandallBtn").click(function () {
        //debugger;

        /*services or industries landing page: the top level has no toggle and is always
          open, so the button reaches only the branches below it - sweeping every nested
          ul the way the handler below does would collapse the whole tree.*/
        if (jQuery(this).parents(".listing").is(standaloneListing)) {
            var landingBtn = jQuery(this);
            var branches = standaloneListing.find("ul.third-level-item");

            if (!landingBtn.hasClass("clicked")) {
                branches.slideDown(function () {
                    jQuery(this).parent().addClass("active");
                });
                standaloneListing.find(".secondlevel > .fa").addClass("fa-minus-circle");
                landingBtn.text(landingBtn.attr("data-collapse") || "Collapse All").addClass("clicked");

                if (_debug) console.log("all branches of the landing page tree open");
            } else {
                branches.slideUp(function () {
                    jQuery(this).parent().removeClass("active");
                });
                standaloneListing.find(".secondlevel > .fa").removeClass("fa-minus-circle");
                landingBtn.text(landingBtn.attr("data-expand") || "Expand All").removeClass("clicked");

                if (_debug) console.log("all branches of the landing page tree closed");
            }

            return;
        }

        if (vpWidth > 767) {
            if (!jQuery(this).hasClass("clicked")) {
                jQuery(".serviceList").find("ul > li > ul").slideDown(function () {
                    jQuery(this).parent().addClass("active");
                });
                jQuery(".serviceList").find("ul > li > span > .fa").addClass("fa-minus-circle");
                jQuery(this).text("Collapse All").addClass("clicked");
                //jQuery(".serviceList").find("ul > li").addClass("active");
            } else {
                jQuery(".serviceList").find("ul > li > ul").slideUp(function () {
                    jQuery(this).parent().removeClass("active");
                });
                jQuery(".serviceList").find("ul > li > span > .fa").removeClass("fa-minus-circle");
                jQuery(this).text("Expand All").removeClass("clicked");

                if (_debug) console.log("all list items of service open");

            }
        } else {
            if (!jQuery(this).hasClass("clicked")) {
                jQuery(this).parents(".listing").find("ul > li > ul").slideDown(function () {
                    jQuery(this).parent().addClass("active");
                });
                jQuery(this).parents(".listing").find("ul > li > span > .fa").addClass("fa-minus-circle");
                jQuery(this).text("Collapse All").addClass("clicked");
                //jQuery(".serviceList").find("ul > li").addClass("active");
            } else {
                jQuery(this).parents(".listing").find("ul > li > ul").slideUp(function () {
                    jQuery(this).parent().removeClass("active");
                });
                jQuery(this).parents(".listing").find("ul > li > span > .fa").removeClass("fa-minus-circle");
                jQuery(this).text("Expand All").removeClass("clicked");
            }

            if (_debug) console.log("all list items of service close");
        }
    });

    /*services or industries landing page: filter the tree as the visitor types. The whole
      tree is already rendered server-side, so this is a local filter - no search request,
      and the hierarchy the page is built around is kept intact. Matching items are shown
      with their subtree and their ancestors (for context); everything else is hidden.
      Column balance is deliberately left alone: a match stays in the column it was
      rendered in, so the two columns go uneven while a filter is active.*/
    jQuery(".listing.treeListing .tree-search").each(function () {
        var searchBox = jQuery(this);

        /*a page can hold two trees side by side, and neither gets a filter then - the box
          is hidden in that case (see main.css) and there is nothing to bind to.*/
        if (!searchBox.is(":visible")) {
            return;
        }

        var listing = searchBox.closest(".listing.treeListing");
        var input = searchBox.find(".tree-search-input");
        var field = searchBox.find(".tree-search-field");
        var expandAllBtn = listing.find(".expandallBtn");
        var noResults = listing.find(".tree-search-noresults");
        var allItems = listing.find("ul.first-level-item li");
        var styledNodes = listing.find("ul.first-level-item").add(allItems).add(listing.find("ul.first-level-item ul"));
        var labels = null;      /*each item's own text, lower-cased - built on first filter*/
        var restoreState = null;/*expand/collapse state to put back when the filter clears*/
        var filterTimer = null;

        function buildLabels() {
            return allItems.map(function () {
                /*an item's own label only: the text of nested levels belongs to those items.
                  Some third-level items render as plain text rather than a link, so read the
                  text content instead of looking for an anchor.*/
                var own = jQuery(this).clone().children("ul").remove().end().text();
                return own.replace(/\s+/g, " ").trim().toLowerCase();
            }).get();
        }

        function snapshot() {
            return {
                styles: styledNodes.map(function () { return jQuery(this).attr("style") || ""; }).get(),
                active: listing.find("li.active"),
                expanded: listing.find(".fa-minus-circle"),
                expandAllText: expandAllBtn.text(),
                expandAllClicked: expandAllBtn.hasClass("clicked"),
                /*a tree with nothing below its second level has no use for the toggle and
                  hides it outright - clearing the filter must not bring it back*/
                expandAllVisible: expandAllBtn.is(":visible")
            };
        }

        function restore(state) {
            styledNodes.each(function (i) {
                var node = jQuery(this);
                if (state.styles[i] === "") {
                    node.removeAttr("style");
                } else {
                    node.attr("style", state.styles[i]);
                }
            });

            allItems.removeClass("active");
            state.active.addClass("active");
            listing.find(".fa").removeClass("fa-minus-circle");
            state.expanded.addClass("fa-minus-circle");
            expandAllBtn.text(state.expandAllText).toggleClass("clicked", state.expandAllClicked).toggle(state.expandAllVisible);
        }

        function expand(items) {
            /*only items that actually hold a nested level carry the active class and the
              +/- icon that the expand/collapse handlers maintain*/
            var branches = items.filter(function () {
                return jQuery(this).children("ul").length > 0;
            });

            branches.addClass("active");
            branches.children("span").children(".fa").addClass("fa-minus-circle");
            branches.children("ul").show();
        }

        function isMatch(label, terms) {
            for (var t = 0; t < terms.length; t++) {
                if (label.indexOf(terms[t]) === -1) {
                    return false;
                }
            }
            return true;
        }

        function filter(term) {
            if (labels === null) {
                labels = buildLabels();
            }

            /*snapshot the state the page was left in, once, before the first filter -
              including whether the toggle below was on show, so clearing the filter can
              put it back the way it was found*/
            if (restoreState === null) {
                restoreState = snapshot();
            }

            /*the "expand all" toggle would fight the filter for the same state, and its
              snapshotted label is what gets put back, so keep it out of the way.*/
            expandAllBtn.hide();

            var terms = jQuery.trim(term).toLowerCase().split(/\s+/);
            var matches = 0;

            allItems.hide();

            for (var i = 0; i < labels.length; i++) {
                if (!isMatch(labels[i], terms)) {
                    continue;
                }

                matches++;
                var item = allItems.eq(i);

                /*the match itself, plus everything below it*/
                item.show();
                expand(item.find("li").show().add(item));

                /*and the branches it hangs off, so the match reads in context*/
                expand(item.parents("li").show());
            }

            noResults.toggle(matches === 0);

            if (_debug) console.log("tree filter '" + term + "': " + matches + " item(s)");
        }

        function clear() {
            if (restoreState !== null) {
                restore(restoreState);
                restoreState = null;
            }

            noResults.hide();
        }

        function apply() {
            var term = jQuery.trim(input.val());

            field.toggleClass("tree-search-filled", term !== "");

            if (term === "") {
                clear();
            } else {
                filter(term);
            }
        }

        input.on("input", function () {
            /*the tree runs to a few hundred items, so coalesce fast typing into one pass*/
            window.clearTimeout(filterTimer);
            filterTimer = window.setTimeout(apply, 120);
        });

        input.on("keyup", function (e) {
            if (e.which === 27) {
                input.val("");
                window.clearTimeout(filterTimer);
                apply();
            }
        });

        searchBox.find(".tree-search-clear").click(function () {
            input.val("").focus();
            window.clearTimeout(filterTimer);
            apply();
        });

        /*a term typed before this ran, or restored by the browser on a back navigation*/
        if (jQuery.trim(input.val()) !== "") {
            apply();
        }

        if (_debug) console.log("tree listing filter bound");
    });

    /*service list*/

    /*country section image height*/
    //debugger;
    jQuery(".herobanner .carousel-inner .item").css({ "height": "auto" });
    function heroimageHeight() {
        //debugger;
        if (vpWidth > 767) {
            jQuery(".herobanner .carousel-inner .item").css({ "height": vpHeight });
        } else {
            jQuery(".herobanner .carousel-inner .item").css({ "height": vpHeight - jQuery("header").height() });
        }
        if (_debug) console.log("home banner height calculation");
    }
    heroimageHeight();
    /*country section image height*/

    /*profile pic height*/
    function equalHeight(column) {
        column.removeAttr("style");
        //if(vpWidth>768){
        //debugger;
        tallest = 0;
        column.each(function () {
            thisHeight = jQuery(this).height();
            if (thisHeight > tallest) {
                tallest = thisHeight;
            }
        });
        column.height(tallest);

        //}
    }

    if (vpWidth > 767) {
        equalHeight(jQuery(".detailPage .mobileIdea .innerPadding > .img-placeholder"));
        //equalHeight(jQuery(".blogLandingPage > .col-sm-6 > .img-placeholder > a"));
        

        //equalHeight(jQuery(".newsArea .row>[class^='col'] > .img-placeholder"));
       // if (_debug) console.log("newa area equal height calculation");
    }

    //if (vpWidth > 768 && (!jQuery.trim(jQuery(".profile-bottom .col-md-7 .col-sm-6").html()) == '')) {
        
    //    equalHeight(jQuery(".profile-bottom>.row>[class^='col']"));
    //    if (_debug) console.log("bio detail page in top header equal height calculation for bottom alignment");
    //}
    /*profile pic height*/

    /*social share repositioning if no content*/
    if (jQuery(".profile-section").size() > 0 && vpWidth > 767) {
        //jQuery(".profile-bottom .col-md-7 .col-sm-6, .profile-bottom .profile-icons").removeAttr("style");
        //jQuery(".profile-bottom .col-md-7 .col-sm-6").each(function () { 
        //    if (jQuery.trim (jQuery(this).html()) == '') {
        //        //jQuery(this).parents(".profile-bottom").find("[class^='col']").css("width", "100%");
        //        jQuery(this).addClass("full-width");
        //        //jQuery(this).parents(".profile-bottom").find(".profile-icons").css("position", "static");
        //        if (vpWidth > 767 && vpWidth < 1400) {
        //            jQuery(this).parents(".profile-section").css("margin", "20px 0 0 0");
        //        }
        //    }

        //    //if(jQuery(this).find("")){
            
        //    //}
        //});

        //if (jQuery(".profile-bottom .col-md-7 > .row").find(".col-sm-6").size() == 0) {
        //    jQuery(".profile-bottom").addClass("full-width");
        //}
    }
    /*social share repositioning if no content*/

    /*icon cloning*/
    function iconCloning() {
        //debugger;
        jQuery(".profile-section .profile-icons.cloned").remove();
        if (vpWidth < 768) {
            jQuery(".profile-icons").clone().addClass("cloned").insertAfter(".profile-section > .row");
        } else {
            jQuery(".profile-section .profile-icons.cloned").remove();
        }
    }
    iconCloning();
    /*icon cloning*/


    /*career section cloning*/
    function careersRightsectioncloning() {
        jQuery(".career-banner-left.cloned").remove();
        if (vpWidth < 768) {
            jQuery(".career-banner-left").clone().addClass("cloned").insertAfter(".singleBgimage");
        } else {
            jQuery(".career-banner-left.cloned").remove();
        }
    }

    careersRightsectioncloning();
    /*career section cloning*/


    /*Search starts*/
    var flag = false;
    var status = false;

    jQuery('.search').click(function () {
        //debugger;
        if (vpWidth > 767 && vpWidth < 1441) {
            menuactivetop = 19;
        } else if (vpWidth > 1440 && vpWidth < 2000) {
            menuactivetop = 6;
        }


        if (flag == false) {
            jQuery(this).addClass('active');

            if (jQuery("header").hasClass("fixed")) {
                jQuery(".utility .search-field-wrap").css("top", 6);
                if (_debug) console.log("in header fixed condition search container top position calculation");

            } else {
                //jQuery(".utility .navigation").removeAttr("style");
            }


            jQuery(this).next(".search-field-wrap").addClass("open").parent().addClass("textWhite");
            jQuery(".menu").addClass("active");

            setTimeout(function () {
                jQuery(".search-field .magic-box-input > input").focus().addClass("focusin");
            },600);

            if (vpWidth < 768) {
                jQuery("body").addClass("fixed");
                if (_debug) console.log("body fixed to disable scroll on search click");
            }
            flag = true;
            if (_debug) console.log("search open");
        }
        else {
            //debugger;
            jQuery(this).removeClass('active');
            jQuery(this).next(".search-field-wrap").removeClass("open").parent().removeClass("textWhite");
            //jQuery("body").removeClass("fixed");
            if (!jQuery(".navigation").hasClass("open")) {
                jQuery(".menu").removeClass("active");

                if (_debug) console.log("remove active class if navigation doesn't have open class");
            }
            flag = false;
            if (_debug) console.log("search closed");
        }
    });

    jQuery(document).on('click', function () {
        //debugger;
        jQuery(".search, .menu").removeClass('active');
        jQuery(".search-field-wrap").removeClass("open").parent().removeClass("textWhite");
        jQuery("h1.mainheading.other span").parent().removeClass("active");
        jQuery("h1.mainheading.other span").find(".fa").removeClass("fa-minus-circle");
        jQuery(".search-page .CoveoSearchPageSearchbox").slideUp();
        flag = false;
        status = false;
        if (_debug) console.log("close search & menu on document click");
    });

    jQuery(document).on('click', '.search, .search-field-wrap, h1.mainheading.other span, .CoveoSearchbox .magic-box .magic-box-input > input', function (event) {
        event.stopPropagation();
    });
    /*Search ends*/


    /*menu starts*/
    jQuery('.menu').click(function () {
        jQuery('.navigation').removeClass('autoShow');
        if (jQuery(".search").hasClass("active")) {
            jQuery(".search, .menu").removeClass("active");
            jQuery(".search-field-wrap").removeClass("open");
            jQuery(".navigation").removeClass("open").parent().removeClass("textWhite");
            jQuery("body").removeClass("fixed");

            jQuery("h1.mainheading.other span").parent().removeClass("active");
            jQuery("h1.mainheading.other span").find(".fa").removeClass("fa-minus-circle");

            if (_debug) console.log("close search & menu if search has active class");
            jQuery(".search-field-wrap .magic-box-input input").val('');
           
            flag = false;
            return false;
        }
        //debugger;
        if (vpWidth > 767 && vpWidth < 1441) {
            menuactivetop = 19;
        } else if (vpWidth > 1440 && vpWidth < 2000) {
            menuactivetop = 6;
        }

        //debugger;
        if (status == false) {

            jQuery(this).addClass('active');

            if (jQuery("header").hasClass("fixed")) {
                jQuery(".utility .navigation").css("top", 6);

                if (_debug) console.log("close search & menu if search has active class");

            } else {
                //jQuery(".utility .navigation").removeAttr("style");
            }
            jQuery(".navigation").addClass("open").parent().addClass("textWhite");
            status = true;

            if (vpWidth < 768) {
                jQuery("body").addClass("fixed");
                if (_debug) console.log("body fixed to disable scroll on menu click");
            }

            if (_debug) console.log("menu opened on menu click");
        }
        else {
            //debugger;
            jQuery('.menu').removeClass('active');
            jQuery(".navigation").removeClass("open").parent().removeClass("textWhite");

            jQuery("body").removeClass("fixed");
            status = false;

            if (_debug) console.log("menu closed on menu click");
        }
    });

    jQuery(document).on('click', '.menu, .navigation', function (event) {
        //debugger;
        event.stopPropagation();
    });

    jQuery('.navigation, .search').on('click', function () {
          jQuery('.navigation').removeClass('autoShow');
    });

    if (jQuery("#carousel-example-generic").size() > 0 || (jQuery(".singleBgimage").size() > 0 && jQuery(".mainblog").size() > 0))

    {
        if (vpWidth > 1024){
        jQuery('.menu').trigger("click");
        if (jQuery('.menu').hasClass('active')) {
            jQuery('.navigation').addClass('autoShow');
        }
        else {
            jQuery('.navigation').removeClass('autoShow');
        }

         setTimeout(function () {
            if (jQuery('.navigation').hasClass('autoShow')) {
                jQuery('.menu').trigger("click");
            }
          },5000);
        }
    } 

    /*menu ends*/

    /*search again component*/
    jQuery("h1.mainheading.other span").click(function () {

        if (!jQuery(this).find(".fa").hasClass("fa-minus-circle")) {
            jQuery(this).parent().addClass("active");
            jQuery(this).find(".fa").addClass("fa-minus-circle");
            jQuery(".search-page .CoveoSearchPageSearchbox").slideDown(function () {
                jQuery(this).find(".magic-box-input input").focus();
            });
            if (_debug) console.log("search container open on click of the search again in search result page");
        } else {
            jQuery(this).parent().removeClass("active");
            jQuery(this).find(".fa").removeClass("fa-minus-circle");
            jQuery(".search-page .CoveoSearchPageSearchbox").slideUp();
            if (_debug) console.log("search container closed on click of the search again in search result page");
        }
    });
    /*search again component*/

    /*left search facet component*/
    jQuery(document).on('click', '.allfilterContainer .coveo-facet-header', function () {
        //jQuery(".search-page .CoveoFacet .fa").click(function () {
        //jQuery(".search-page .CoveoFacet .coveo-facet-header").removeClass("clicked");
        if (!jQuery(this).find(".fa").hasClass("fa-minus-circle")) {
            jQuery(this).addClass("clicked");
            jQuery(this).find(".fa").addClass("fa-minus-circle");
            jQuery(this).parent().find(".coveo-facet-values, .coveo-facet-footer").slideDown();
        } else {
            jQuery(this).removeClass("clicked");
            jQuery(this).find(".fa").removeClass("fa-minus-circle");
            jQuery(this).parent().find(".coveo-facet-values, .coveo-facet-footer").slideUp();
        }
     });
    /*left search facet component*/

    /*sticky navigation*/
    function nav() {


        //var start = jQuery("header").offset().top;
        var headerHeight = jQuery("header").height();
        var logoImage = jQuery("header").find(".logo img");
        var originalSrc = logoImage.attr("src");
      
        //if(jQuery(window).width()>=1024){
        jQuery.event.add(window, "scroll", function () {
            //debugger;
            var scrollposition = jQuery(window).scrollTop();

            if (vpWidth > 767 && vpWidth < 1441) {
                menutop = 19;
                headertopmargin = 30;
            } else if (vpWidth > 1440 && vpWidth < 2000) {
                menutop = 6;
                menutopscrolled = 12;
                headertopmargin = 58;
            }

            if (vpWidth > 767) {
                if (scrollposition > headerHeight-35) {

                    if (_debug) console.log("fix menu if scroll is greater than header height");

                    jQuery("header").css({ 'background-color': '#fff', 'box-shadow': '0 0 3px rgba(0,0,0,0.7)', 'margin': '0', 'transition': 'all 300ms ease' }).addClass('fixed');
                    var dataSrc = logoImage.attr("dataimage");

                    if (_debug) console.log("set black logo image src on scroll");
                    if (logoImage.attr("src") !== dataSrc) {
                        logoImage.attr("src", dataSrc);
                    }
                    jQuery("header").find(".utility").addClass("scrolled");
                    jQuery(".logo").css({ 'transition': 'all 300ms ease', 'margin-top': 6 });
                    jQuery(".navigation").removeAttr("style");

                    if (jQuery(".menu").hasClass('active')) {
                        if (_debug) console.log("set navigation & search container top position if menu has active class");
                        //debugger;
                        jQuery(".navigation, .search-field-wrap").css("top", 6);
                        //
                        if (vpWidth > 767 && vpWidth < 1441) {

                            jQuery(".utility").css({ "top": menutop, "transition": "all 300ms ease" });
                            if (_debug) console.log("set utility top position on scroll in 767 resolution to 1440 resolution if menu has active class");
                        } else if (vpWidth > 1440 && vpWidth < 2000) {
                            jQuery(".utility").css({ "top": menutopscrolled, "transition": "all 300ms ease" });
                            if (_debug) console.log("set utility top position on scroll in 1440 resolution to 2000 resolution if menu has active class");
                        }



                    } else {
                        //debugger;
                        if (_debug) console.log("set navigation & search container top position if menu has not active class");
                        if (vpWidth > 767 && vpWidth < 1441) {
                            jQuery(".utility").css({ "top": menutop, "transition": "all 300ms ease" });
                            if (_debug) console.log("set navigation top position on scroll in 767 resolution to 1440 resolution if menu has not active class");
                        } else if (vpWidth > 1440 && vpWidth < 2000) {
                            //console.log(menutop + "2");
                            jQuery(".utility").css({ "top": menutopscrolled, "transition": "all 300ms ease" });
                            if (_debug) console.log("set navigation top position on scroll in 1440 resolution to 2000 resolution if menu has not active class");
                        }


                    }

                } else {

                    if (_debug) console.log("remove fix menu if scroll is smaller than header height");

                    jQuery("header").css({ 'background-color': 'transparent', 'box-shadow': 'none' }).removeClass('fixed');
                    jQuery(".utility, .logo").removeAttr("style");

                    if (jQuery(".menu").hasClass('active')) {
                        jQuery(".navigation, .search-field-wrap, .search").removeAttr("style");
                        if (_debug) console.log("Set header top position on scroll if menu has active class in header normal position");

                        if (vpWidth > 767 && vpWidth < 1441) {
                            jQuery("header").css({ 'margin-top': headertopmargin });
                            jQuery(".navigation,.search-field-wrap").css({ 'top': headertopmargin });
                            if (_debug) console.log("set header top position on scroll in 767 resolution to 1440 resolution if menu has active class in normal position");
                        } else if (vpWidth > 1440 && vpWidth < 2000) {
                            jQuery("header").css({ 'margin-top': headertopmargin });
                            jQuery(".navigation,.search-field-wrap").css({ 'top': headertopmargin });
                            if (_debug) console.log("set header top position on scroll in 1440 resolution to 2000 resolution if menu has active class in normal position");
                        }
                    } else {
                        if (_debug) console.log("Set header top position on scroll if menu has not active class in header normal position");
                        if (vpWidth > 767 && vpWidth < 1441) {
                            jQuery("header").css({ 'margin-top': headertopmargin });
                            jQuery(".navigation,.search-field-wrap").css({ 'top': headertopmargin });
                            if (_debug) console.log("Set header top position on scroll if menu has not active class in header normal position in 767 resolution to 1440 resolution");
                        } else if (vpWidth > 1440 && vpWidth < 2000) {
                            jQuery("header").css({ 'margin-top': headertopmargin });
                            jQuery(".navigation,.search-field-wrap").css({ 'top': headertopmargin });
                            if (_debug) console.log("Set header top position on scroll if menu has not active class in header normal position in 1440 resolution to 2000 resolution");
                        }
                    }

                    if (_debug) console.log("set original logo image src after scroll");
                    logoImage.attr("src", originalSrc);
                    jQuery("header").find(".utility").removeClass("scrolled");

                }
            }
        });

    }

    //if (jQuery("body").find(".profile-section").size()==0) {
    nav();
    //};
    /*sticky navigation*/

    /*footer fixed*/
    var docHeight = jQuery(document).height();
    function footerfixed() {
        //debugger;
        jQuery("footer").removeAttr("style");
        // console.log(docHeight);
        // console.log(vpHeight);
        if (docHeight <= vpHeight) {
            jQuery("footer").addClass("fixed");
            if (_debug) console.log("footer fixed if document height is greater than viewport height");
        } else {
            jQuery("footer").removeClass("fixed");
            if (_debug) console.log("remove fixed class if document height is less than viewport height");
        }
    }

    try {
        //if (Coveo.jQuery(".CoveoResult").size() > 0) {
        //console.log(Coveo.jQuery(".CoveoResult").size());
        footerfixed();
        // }
    }
    catch (err) {
        console.log("utility.js footerfixed:" + err);
    }
    /*footer fixed*/


    /*rightPanelnav*/
    var serviceTop = jQuery("header").height() + 40;
    jQuery(".rightPanelnav li").click(function () {
        //debugger;
        jQuery(".rightPanelnav li").removeClass("active");
        jQuery(this).addClass("active");
        var dataRel = jQuery(this).attr("data-rel");
        jQuery('html, body').animate({ scrollTop: jQuery("#" + dataRel).offset().top - serviceTop }, 750);
    });
    /*rightPanelnav*/


    /*on scroll bullet highlight*/
    jQuery(window).scroll(function () {
        //debugger;
        if (vpWidth > 767) {
            var windscroll = jQuery(window).scrollTop();
            var headerHeight = jQuery('header').height() + 40;
            if (windscroll >= 100) {


                jQuery('.scrollableItem').each(function () {
                    if ((jQuery(this).offset().top - headerHeight) <= windscroll) {
                        //console.log(jQuery('.scrollableItem').length);
                        var getId = jQuery(this).attr('id');
                       // console.log(getId + 'ID');

                        jQuery('.rightPanelnav li').removeClass('active');
                        jQuery(".rightPanelnav li[data-rel='" + getId + "']").addClass('active');

                        if (_debug) console.log("Right Panel link active on scroll through each heading on the page");


                        //jQuery('.rightPanelnav li').each(function () {
                        //    var listAttr = jQuery(this).attr('data-rel');
                        //    console.log(listAttr +'datarel');
                        //    if (listAttr == getId) {
                        //        jQuery('.rightPanelnav li').removeClass('active');
                        //        jQuery(".rightPanelnav li[data-rel='" + getId + "']").addClass('active');
                               
                        //    }
                        //});
                    }
                });

            } else {
                //jQuery('.rightPanelnav li').removeClass('active');
                //jQuery('#bs-example-navbar-collapse-1 li:first-child').addClass('selected');
            }
        }

    }).scroll();

    /*on scroll bullet highlight*/

    /*rightPanel fixed*/
    jQuery.event.add(window, "scroll", function () {
        maxWidth = jQuery(".rightPanel").width();
        jQuery(".rightPanel").removeClass("fixed").removeAttr("style");
        var scrollposition = jQuery(window).scrollTop();
        var headerHeight = jQuery("header").height() * 2;
        if (vpWidth > 767) {
            if (_debug) console.log("Right Panel link active on scroll through each heading on the page in resolution greater than 767");
            if (scrollposition > headerHeight) {
                //console.log(maxWidth);
                jQuery(".rightPanel").addClass("fixed").css("max-width", maxWidth);
                if (_debug) console.log("Right Panel link add class fixed on scroll if scroll top is greater than header height in resolution greater than 767");
            } else {
                jQuery(".rightPanel").removeClass("fixed").removeAttr("style");
                if (_debug) console.log("Right Panel link remove class fixed on scroll if scroll top is lesser than header height in resolution greater than 767");
            }
        }
    });
    /*rightPanel fixed*/

    /*leftPanel fixed*/
    var maxWidth = jQuery(".leftNav").width();
    jQuery.event.add(window, "scroll", function () {
        var scrollposition = jQuery(window).scrollTop();
        var headerHeight = jQuery(".profilePic").height();
        if (vpWidth > 767) {
            
            if (scrollposition > headerHeight) {
                jQuery(".descriptionsection .leftNav").addClass("fixed").css("max-width", maxWidth);
                if (_debug) console.log("Left Panel add class fixed on scroll if scroll top is greater than header height in resolution greater than 767");
            } else {
                jQuery(".descriptionsection .leftNav").removeClass("fixed").removeAttr("style");
                if (_debug) console.log("Left Panel remove class fixed on scroll if scroll top is lesser than header height in resolution greater than 767");
            }
        }
    });
    /*leftPanel fixed*/

    /*fliter collapsible*/
    jQuery(".filterCollapsible span").click(function () {
        //debugger;

        jQuery(this).parents(".filterSet").find("input").removeAttr("checked");
        jQuery(this).parents(".filterSet").find(".customCheckbox").removeClass("clicked");
        jQuery(".bio-list").show();
        jQuery(".more").each(function () {
            if (jQuery(this).find("span").text() == "Less") {
                jQuery(this).trigger("click");
            }
        });
        //jQuery(".bio-list").find(".more").trigger("click");
       
            //var dataRel = jQuery(this).attr("data-rel");
            //if (!jQuery(this).hasClass("clicked")) {
            //    jQuery(".filterCollapsible").removeClass("clicked").find(".fa").removeClass("fa-minus");
               
            //    jQuery(this).addClass("clicked").find(".fa").addClass("fa-minus");
               
            //    if (vpWidth > 1024) {
            //        jQuery(".filterDatacontainer").removeClass("opened");
            //        jQuery("#" + dataRel).addClass("opened");
            //        jQuery('html, body').animate({ scrollTop: jQuery(".dropdownfacet").offset().top - jQuery("header").height() }, 750);
            //    } else {
            //        jQuery(".filterDatacontainer").hide();
            //        jQuery(this).next().slideDown();
            //        //jQuery('html, body').animate({ scrollTop: jQuery(".coveo-dropdown-background").offset().top - (jQuery("header").height() + 20) }, 750);
            //    }
            //    if (_debug) console.log("services filter opened if it has not class clicked");

            //} else {
            //    if (vpWidth > 1024) {
            //        jQuery("#" + dataRel).removeClass("opened");
            //    } else {
            //        jQuery(this).next().slideUp();
            //    }
            //    jQuery(this).removeClass("clicked").find(".fa").removeClass("fa-minus");
            //    if (_debug) console.log("services filter closed");
            //}
       
    });

    //jQuery(document).on('click', function () {
    //    //debugger;
    //    jQuery('.filterDatacontainer').removeClass('opened');
    //    jQuery(".filterCollapsible").removeClass('clicked').find(".fa").removeClass("fa-minus");;
    //});

    //jQuery(document).on('click', '.filterCollapsible, .filterDatacontainer', function (event) {
    //    event.stopPropagation();
    //});
    /*fliter collapsible*/

   

    /*bio profile header top*/
    function bioprofileTopmargin() {
        jQuery(".descriptionsection").removeAttr("style");

        if (vpWidth < 768) {
            bodymarginTop = jQuery("header").height() + jQuery(".profile-section").height() - 28;
        } else {
            bodymarginTop = jQuery(".profile-section").height() - 36;
        }
        jQuery(".descriptionsection").css("margin-top", bodymarginTop);

    }
    //bioprofileTopmargin();
    /*bio profile header top*/

    /* start js for checkbox */
    jQuery(document).on('click', '.filterDatacontainer label', function () {
        //debugger;
        if (jQuery(this).parent().find("input").attr("checked") == 'checked') {
            jQuery(this).parent().find("input").removeAttr('checked');
            jQuery(this).removeClass("clicked");		//alert('checked');
            //jQuery('.awe-header .custCheck input[type="checkbox"]').removeAttr('checked');
            // jQuery('.awe-header .custCheck input[type="checkbox"]').parent().css("background-position", "0 0");
        } else {
            jQuery(this).addClass("clicked");	//alert('Un checked');
            jQuery(this).parent().find("input").attr("checked", "checked");

            //var isAllChecked = true;
            //jQuery('.awe-content .custCheck input').each(function () {
            //    if ((jQuery(this).attr("checked") != 'checked')) {
            //        isAllChecked = false;
            //    }
            //});

            //if (isAllChecked) {
            //    jQuery('.awe-header .custCheck input[type="checkbox"]').attr("checked", "checked");
            //    jQuery('#chkAll').parent().css("background-position", "0 -18px");
            //}
        };
    });

    //jQuery(document).on('click', '#chkAll', function () {
    //    if (jQuery(this).attr("checked") == 'checked') {
    //        jQuery(this).parents(".awe-header").next().find(".custCheck").css("background-position", "0 -18px");
    //        jQuery(this).parents(".awe-header").next().find(".custCheck input").attr("checked", "checked");
    //    } else {
    //        jQuery(this).parents(".awe-header").next().find(".custCheck").css("background-position", "0 0");
    //        jQuery(this).parents(".awe-header").next().find(".custCheck input").removeAttr("checked");
    //    };
    //});
    /* end js for checkbox */

    /*bio profile tab*/
    //var bioTop = jQuery("header").height() + jQuery(".profile-section").height() - 20;
    var bioTop = jQuery("header").height() + 40;
    jQuery(".leftNav li").not(".apply-body .leftNav li").click(function () {
        //debugger;
        jQuery(".leftNav li").removeClass("active");
        jQuery(this).addClass("active");
        var dataRel = jQuery(this).attr("data-rel");
        jQuery('html, body').animate({ scrollTop: jQuery("#" + dataRel).offset().top - bioTop }, 750);
    });


    jQuery(".mobileTab").click(function () {
        //debugger;
        bodymarginTop = jQuery("header").height() + jQuery(this).outerHeight() + 5;
        var dataRel = jQuery(this).attr("data-rel");
        if (!jQuery(this).hasClass("clicked")) {
            jQuery(".collapsePanel").hide();
            jQuery(".mobileTab").removeClass("clicked").find(".fa").removeClass("fa-minus");
            jQuery(this).addClass("clicked").find(".fa-plus").addClass("fa-minus");
            jQuery("#" + dataRel).slideDown(function () {
                jQuery("html, body").animate({ scrollTop: jQuery(this).offset().top - bodymarginTop }, 300);
                jQuery("html, body").scroll({ scrollTop: jQuery(this).offset().top - bodymarginTop }, 300);
            });
        } else {
            jQuery(this).removeClass("clicked").find(".fa-plus").removeClass("fa-minus");
            jQuery("#" + dataRel).slideUp();
        }
    });

    /*bio profile tab*/

    /*on scroll bullet highlight*/
    jQuery(window).scroll(function () {
        //debugger;
        if (vpWidth > 767) {
            var windscroll = jQuery(window).scrollTop();
            var headerHeight = jQuery('header').height() + 40;
            if (windscroll >= 100) {
                jQuery('.scrollable').each(function (i) {
                    if ((jQuery(this).offset().top - headerHeight) <= windscroll) {
                        var getId = jQuery(this).attr('id');

                        jQuery('.leftNav li').removeClass('active');
                        jQuery(".leftNav li[data-rel='" + getId + "']").addClass('active');


                        //jQuery('.leftNav li').each(function () {
                        //    var listAttr = jQuery(this).attr('data-rel');
                        //    if (listAttr == getId) {
                        //        jQuery('.leftNav li').removeClass('active');
                        //        jQuery(".leftNav li[data-rel='" + getId + "']").addClass('active');
                        //    }
                        //});
                    }
                });

            } else {
                //jQuery('.rightPanelnav li').removeClass('active');
                //jQuery('#bs-example-navbar-collapse-1 li:first-child').addClass('selected');
            }
        }

    }).scroll();

    /*on scroll bullet highlight*/

    jQuery(document).on("click", ".back", function () {

        jQuery(".mapDetail").slideUp(function () {
            jQuery(".countrylisting").fadeIn(500);
        });
    });


    /*map container*/


    /*bio-detail page*/
    jQuery(".profile-icons li").eq(1).addClass("mobile");
    /*bio-detail page*/


    /*service landing page*/
    jQuery(".more").not(".inner .more").click(function () {
        //debugger;
        var dataLess = jQuery(this).find("span").attr("data-less");
        var dataMore = jQuery(this).find("span").attr("data-more");

        if (!jQuery(this).find(".fa").hasClass("fa-minus-circle")) {
            jQuery(this).parent().parent().find(".detailText").slideDown().css("clear","both");
            jQuery(this).find("span").text(dataLess);
            jQuery(this).find(".fa").addClass("fa-minus-circle");
        } else {
            jQuery(this).parent().parent().find(".detailText").slideUp().css("clear", "both");
            jQuery(this).find("span").text(dataMore);
            jQuery(this).find(".fa").removeClass("fa-minus-circle");
        }


    });
    /*service landing page*/



    /*carousel control*/
    if (jQuery("#carousel-example-generic .item").size() == 1) {
        //console.log(jQuery("#carousel-example-generic .item").size());
        jQuery(".carousel-controls").hide();
    }
    /*carousel control*/

    /*logo image control*/
    var mobilelogoSrc = jQuery("header").find(".logo img").attr("dataimage");
    var originallogoSrc = jQuery("header").find(".logo img").attr("src");

    function logo() {
        if (vpWidth < 768) {
            jQuery("header").find(".logo img").attr("src", mobilelogoSrc);
        } else {
            jQuery("header").find(".logo img").attr("src", originallogoSrc);
        }
    }
    logo();
    /*logo image control*/

    /*home page no carousel css*/
    if (jQuery(".carousel-inner").size() > 0) {

        if (jQuery("#carousel-example-generic").size() == 0 && jQuery(".detailPage").size() == 0 && jQuery(".ideas").size() == 0) {
            jQuery(".body-container").css("padding-top", 150);
        }
    }
    /*home page no carousel css*/

    /*search page li equal width*/
    function liWidth() {
        //debugger;
        var liWidth = jQuery(".coveo-main-section .coveo-tab-section").width() - 16;
        //console.log(liWidth);
        var liLength = jQuery(".coveo-main-section .CoveoTab").size();
        var eachWidth = parseInt(liWidth / liLength);
        jQuery(".coveo-main-section .CoveoTab").removeAttr("style");
        jQuery(".coveo-main-section .CoveoTab").width(eachWidth);
    }

    if (vpWidth > 767) {
        liWidth();
    }
    
    /*search page li equal width*/


    //SectionDescription li click
    jQuery(".SectionDescription .leftNav li").eq(0).addClass("active");
    jQuery(".SectionDescription .leftNav li").click(function () {
        jQuery(".SectionDescription .leftNav li").removeClass("active");
        jQuery(this).addClass("active");
        var thisId = jQuery(this).attr("data-rel");
        jQuery(".panel-hide").hide();
        jQuery('#' + thisId).show();
    });

    
    //SectionDescription li click


    //leadership page selection
    jQuery(".filterSet li .customCheckbox").click(function () {
        //debugger;
        jQuery(".bio-list").show();
        var thisId = jQuery(this).parent().attr("data-rel");
        jQuery("#" + thisId).siblings(".bio-list").hide();
        jQuery(".filterSet li .customCheckbox").removeClass("clicked");
        if (!jQuery(this).hasClass("clicked")) {
            jQuery(this).addClass("clicked");
            jQuery(this).parent().find("input[type=radio]").attr("checked", "checked");
        } else {
            jQuery(this).removeClass("clicked");
            jQuery(this).parent().find("input[type=radio]").removeAttr("checked");
        }
        jQuery("#" + thisId).find(".more").trigger("click");
    });

    //jQuery(".filterCollapsible span").click(function () {
    //    jQuery(".bio-list").show();
    //    jQuery(".filterSet li input").removeAttr("checked");
    //    jQuery(".filterSet li .customCheckbox").removeClass("clicked");
    //    jQuery(".more").trigger("click");
    //});
    //leadership page selection



    //no service or industry present
    jQuery(".serviceList").find(".listing").each(function () {
        //debugger;
        if (jQuery.trim(jQuery(this).html()) == "") {
            //console.log(jQuery(this).html());
            jQuery(this).parent().addClass("onlyOnesection");
        } else {
            jQuery(this).parent().removeClass("onlyOnesection");
        }

        //if no sub child then no expandall button
        if (jQuery(".first-level-item").find(".second-level-item").length == 0) {
            jQuery(".first-level-item").parents(".listing").find(".expandallBtn").hide();
        }
        //if no sub child then no expandall button
    });
    //no service or industry present

   
    jQuery(".personalInformation .mobileTab:last-child").addClass("lastChild");


    //error page styling adding class
    if (jQuery(".errorpage").size() > 0) {
        jQuery(".detailPage").addClass("noBdr");
    }
    //error page styling adding class

    //team leaders view all click in three member case
    jQuery("#teamleaders h2.b-heading span").click(function () {
        
        if (jQuery(this).text() == "View All") {
            jQuery(this).text("View Less");
            jQuery(this).parents("#teamleaders").find(".row > .spacebottom").show();
        } else {
            jQuery(this).text("View All");
            jQuery(this).parents("#teamleaders").find(".spacebottom:nth-child(n+4)").hide();
        }
    });


    //team leaders view all click in four member case
    jQuery(".commonteamleaders h2.b-heading span").click(function () {

        if (jQuery(this).text() == "View All") {
            jQuery(this).text("View Less");
            jQuery(this).parents(".commonteamleaders").find(".row > .spacebottom").show();
        } else {
            jQuery(this).text("View All");
            jQuery(this).parents(".commonteamleaders").find(".spacebottom:nth-child(n+5)").hide();
        }
    });

    jQuery(".teamleaders .spacebottom").each(function (i) {
        if (i != 0 && i % 3 == 0) {
            jQuery(this).css("clear","both");
        }
    });


    
    //team leaders view all click
    /* start js for checkbox */
    jQuery(document).on('click', '.halfAvailableWidth label', function () {
        //debugger;
        if (jQuery(this).parent().find("input").attr("checked") == 'checked') {
            jQuery(this).parent().find("input").removeAttr('checked');
            jQuery(this).removeClass("clicked");		//alert('checked');
            //jQuery('.awe-header .custCheck input[type="checkbox"]').removeAttr('checked');
            // jQuery('.awe-header .custCheck input[type="checkbox"]').parent().css("background-position", "0 0");
        } else {
            jQuery(this).addClass("clicked");	//alert('Un checked');
            jQuery(this).parent().find("input").attr("checked", "checked");

            /* var isAllChecked = true;
             jQuery('.awe-content .custCheck input').each(function () {
                 if ((jQuery(this).attr("checked") != 'checked')) {
                     isAllChecked = false;
                 }
             });
 
             if (isAllChecked) {
                 jQuery('.awe-header .custCheck input[type="checkbox"]').attr("checked", "checked");
                 jQuery('#chkAll').parent().css("background-position", "0 -18px");
             }*/
        };
    });
    /*end js for checkbox*/

    //coveo - facet - dropdown - header on click set conatiner padding left

    jQuery(document).on("click", ".coveo-facet-dropdown-header", function () {
        jQuery(".body-container > .container").css("padding-left", "15px");

        if (jQuery(this).parents(".filtersection").size() > 0) {
            jQuery(".coveo-facet-dropdown-content").css({ "width": "100%", "left": "0", "top": "-20%" });
        }
    });

    jQuery(document).on("click", ".coveo-dropdown-background", function () {
        jQuery(".body-container > .container").removeAttr("style");
    });
    //coveo - facet - dropdown - header on click set conatiner padding left

    //stats counting & add class according to that
    if (jQuery(".stats .bdr-top").size() > 0) {
        var count = jQuery(".bdr-top > .col-sm-4").size();
        jQuery(".bdr-top").addClass("num"+count);
    }
    //stats counting & add class according to that


    //ideas section remove if no content available
    if (jQuery('.idaes').length == 0) {
        jQuery('.leftNav').children('[data-rel="insights"]').remove();
        jQuery('.rightPanelnav').children('[data-rel="insights"]').remove();
    }
    //ideas section remove if no content available


    //right video trail cloning
    var videoClone = jQuery(".videoPlaceholder").clone();
    if (jQuery(".rightPanel > .videoPlaceholder").size() == 0) {
        jQuery(".rightPanel+.videoPlaceholder").remove();
        jQuery(".rightPanel").append(videoClone);
    }
    //right video trail cloning


   
    //pop up open on clicking mail icon
    jQuery(document).on('click', ".mailDisclaimer", function () {
        jQuery('.email-Popup-lightbox').show();
        var attrEmail = jQuery(this).attr('attr-email');
        jQuery('.accept-email').attr('href', attrEmail);
    });
    jQuery(document).on('click', '.close-email-popup,.accept-email', function () {
        jQuery('.email-Popup-lightbox').hide();
    })


    //check if icons are clicked or not for window resize
    iconsClick = false;
    jQuery(".profile-icons li, .contacticons li.print").click(function () {
        iconsClick = true;
    });


    AOS.init({});
    

    if (jQuery("#wffm51bd9e0010774ca1bc443e527040d6c5").size() > 0) {
        jQuery("#wffm51bd9e0010774ca1bc443e527040d6c5_Sections_0__Fields_3__Id, #wffm51bd9e0010774ca1bc443e527040d6c5_Sections_0__Fields_2__Id, #wffm51bd9e0010774ca1bc443e527040d6c5_Sections_0__Fields_1__Id, #wffm51bd9e0010774ca1bc443e527040d6c5_Sections_0__Fields_0__Id").parent().addClass("halfAvailableWidth");

    }


    jQuery(window).resize(function () {


        if (jQuery(window).width() != vpWidth) {
            //debugger;
            vpWidth = viewport().width;
            vpHeight = viewport().height;

            flyoutHeight();
            if (vpWidth > 767) {
                flyoutmenuresize();
            }
        }

        if (!isTouchDevice()) {


            vpWidth = viewport().width;
            vpHeight = viewport().height;

            heroimageHeight();
            //profileClear();
            flyoutHeight();
            if (vpWidth > 767) {
                flyoutmenuresize();
            }

            if (iconsClick == false) {
                jQuery("header, .logo, .logo-black, .search, .body-container > .container,.navigation, .search-field-wrap").removeAttr("style");

                if (vpWidth > 1440 && vpWidth < 2000) {
                    jQuery(".navigation, .search-field-wrap").css({ 'top': headertopmargin });
                }
                jQuery(".utility").removeClass("scrolled");
                jQuery("header").removeClass("fixed");
            }

            jQuery(".profile-bottom>.row>[class^='col']").removeAttr("style");
            if (vpWidth > 768) {
                equalHeight(jQuery(".profile-bottom>.row>[class^='col']"));
            }

            jQuery("body").removeClass("fixed");
            iconCloning();
            careersRightsectioncloning();
            jQuery(".collapsePanel").removeAttr("style");
            logo();
            footerfixed();

            //every resize set the scroll to top
            jQuery('html, body').animate({ scrollTop: 0 });
        }


    });

    function ValidEmailAddress(emailAddress) {
        var expr = new RegExp(/^(("[\w-\s]+")|([\w-]+(?:\.[\w-]+)*)|("[\w-\s]+")([\w-]+(?:\.[\w-]+)*))(@((?:[\w-]+\.)*\w[\w-]{0,66})\.([a-z]{2,6}(?:\.[a-z]{2})?)jQuery)|(@\[?((25[0-5]\.|2[0-4][0-9]\.|1[0-9]{2}\.|[0-9]{1,2}\.))((25[0-5]|2[0-4][0-9]|1[0-9]{2}|[0-9]{1,2})\.){2}(25[0-5]|2[0-4][0-9]|1[0-9]{2}|[0-9]{1,2})\]?jQuery)/i);
        return expr.test(emailAddress);
    };

    jQuery("#btnGatedContent").click(function () {
        //debugger;
        jQuery("#registerReg input").removeClass('errorVal');
        jQuery('#registerReg .input-loading').show();
        var fname = jQuery("#txtFName").val();
        var lname = jQuery("#txtLName").val();
        var cname = jQuery("#txtCName").val();
        var email = jQuery("#txtEmail").val();
        if (fname.trim() == "" || lname.trim() == "" || cname.trim() == "" || email == "") {
            if (fname == "") {
                jQuery("#txtFName").addClass('errorVal');
            }
            if (lname == "") {
                jQuery("#txtLName").addClass('errorVal');
            }
            if (cname == "") {
                jQuery("#txtCName").addClass('errorVal');
            }
            if (email == "") {
                jQuery("#txtEmail").addClass('errorVal');
            }
            jQuery('#registerReg .input-loading').hide();
            return false;
        }
        if (!ValidEmailAddress(email)) {
            jQuery("#txtEmail").addClass('errorVal');
            jQuery('#registerReg .input-loading').hide();
            return false;
        }

        var url = window.location.href;
        jQuery.ajax({
            url: location.origin + "/api/sitecore/Ideas/GatedContent",
            type: "Post",
            data: "{'fname': '" + fname + "','lname': '" + lname + "','cname': '" + cname + "','email': '" + email + "','attachmentUrl': '" + url + "'}",
            dataType: "html",
            traditional: true,
            contentType: "application/json; charset=utf-8",
            success: function (data) {
                jQuery('#registerReg .input-loading').hide();
                if (data) {
                    jQuery('#registerReg').hide();
                    window.location.href = whitePaperHref;
                } else {
                    alert("Error occurs on the Database level!");
                }
            }
        });
    });



    jQuery("#btnGatedContentCancel").click(function () { 
        window.location.href = whitePaperHref;
    });



    jQuery('.gatedContent a').on('click', function (event) {
        //debugger;
        event.preventDefault();
        jQuery("#registerReg input").removeClass('errorVal');
        jQuery("#txtFName").val("");
        jQuery("#txtLName").val("");
        jQuery("#txtCName").val("");
        jQuery("#txtEmail").val("");
        whitePaperHref = jQuery(this).attr('href');
        jQuery('#registerReg').show();
    })

    jQuery('#registerReg .close-reg-popup').on('click', function () {
        jQuery('#registerReg').hide();
    })

    /* Device Orientation */

    /* for touch experience start */
    if (isTouchDevice()) {
        window.addEventListener("orientationchange", updateOrientation);
    }
    /* for touch experience start */

    function updateOrientation() {
        vpWidth = viewport().width;
        vpHeight = viewport().height;
        //setTimeout(function(){},200);

        heroimageHeight();
        //profileClear();

        flyoutHeight();
        if (vpWidth > 767) {
            flyoutmenuresize();
        }

        if (iconsClick == false) {
            jQuery("header, .logo, .logo-black, .search, .body-container > .container").removeAttr("style");
            jQuery(".utility").removeClass("scrolled");
        }

        if (vpWidth < 768) {
            jQuery(".menu").css("top", 0);
        }

       

        jQuery(".profile-bottom>.row>[class^='col']").removeAttr("style");
        if (vpWidth > 768) {
            equalHeight(jQuery(".profile-bottom>.row>[class^='col']"));
        }

        iconCloning();
        careersRightsectioncloning();
        jQuery("body").removeClass("fixed");
        jQuery(".collapsePanel").removeAttr("style");
        footerfixed();
    }

    /* Device Orientation */  
});

