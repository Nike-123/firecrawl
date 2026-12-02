triggerGoal = function (goalType) {
    $.ajax({
        type: "POST",
        url: location.origin + "/api/sitecore/Goal/triggerGoal",
        data: { goalType: goalType },
        success: function (data) {
        },
        error: function () {
           // alert("Error occured!!")
        }
    });
};